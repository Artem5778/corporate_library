import os, uuid, hashlib, tempfile, time
from typing import Optional
import httpx, psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, UploadFile, File, Header, HTTPException, Depends, Query
from fastapi.responses import StreamingResponse
from minio import Minio
from jose import jwt, JWTError
from psycopg.types.json import Jsonb
from access import can_read, can_publish_shared

DATABASE_URL=os.environ['DATABASE_URL']
S3=Minio(os.environ['S3_ENDPOINT'], access_key=os.environ['S3_ACCESS_KEY'], secret_key=os.environ['S3_SECRET_KEY'], secure=False)
BUCKET=os.getenv('S3_BUCKET','documents')
ISSUER=os.environ['OIDC_ISSUER']; JWKS_URL=os.environ['OIDC_JWKS_URL']; AUDIENCE=os.getenv('OIDC_AUDIENCE','library-api')
MAX_BYTES=int(os.getenv('MAX_FILE_BYTES','52428800'))
ALLOWED={'application/pdf','text/plain','image/png','image/jpeg','application/vnd.openxmlformats-officedocument.wordprocessingml.document'}
app=FastAPI(title='Corporate Library API')
_jwks=None

@app.on_event('startup')
def ensure_bucket():
 last_error = None
 for attempt in range(12):
  try:
   if not S3.bucket_exists(BUCKET): S3.make_bucket(BUCKET)
   return
  except Exception as e:
   last_error = e
   if attempt < 11: time.sleep(5)
 raise RuntimeError('MinIO bucket initialization failed after retries') from last_error

def db(): return psycopg.connect(DATABASE_URL,row_factory=dict_row)
def jwks(force=False):
 global _jwks
 if _jwks is None or force:
  try:
   with httpx.Client(timeout=5) as c:
    r=c.get(JWKS_URL);r.raise_for_status();_jwks=r.json().get('keys',[])
  except Exception as e: raise HTTPException(503,'Identity provider unavailable') from e
 return _jwks

def current_user(authorization: Optional[str]=Header(default=None)):
 if not authorization or not authorization.startswith('Bearer '): raise HTTPException(401,'Bearer token required')
 token=authorization[7:]
 try:
  kid=jwt.get_unverified_header(token).get('kid')
  key=next((k for k in jwks() if k.get('kid')==kid),None)
  if key is None: key=next((k for k in jwks(force=True) if k.get('kid')==kid),None)
  if not kid or key is None: raise HTTPException(401,'Unknown signing key')
  claims=jwt.decode(token,key,algorithms=['RS256'],audience=AUDIENCE,issuer=ISSUER)
  if not claims.get('sub'): raise HTTPException(401,'Subject missing')
  return {'sub':claims['sub'],'username':claims.get('preferred_username',claims['sub']),'roles':claims.get('realm_access',{}).get('roles',[])}
 except HTTPException: raise
 except JWTError as e: raise HTTPException(401,'Invalid access token') from e

def require(*roles):
 def check(user=Depends(current_user)):
  if not set(user['roles']).intersection(roles): raise HTTPException(403,'Insufficient role')
  return user
 return check

def audit(actor,action,doc_id=None,details=None):
 with db() as c: c.execute('INSERT INTO audit_events(actor,action,document_id,details) VALUES (%s,%s,%s,%s)',(actor,action,doc_id,Jsonb(details or {})))

@app.get('/api/health')
def health():
 try:
  with db() as c:c.execute('SELECT 1')
  return {'status':'ok'}
 except Exception as e: raise HTTPException(503,'Database unavailable') from e

@app.get('/api/me')
def me(user=Depends(current_user)): return user

@app.post('/api/documents')
def upload(file:UploadFile=File(...),title:str='',visibility:str='private',user=Depends(require('reader','librarian','admin'))):
 if visibility not in {'private','shared'}: raise HTTPException(400,'Invalid visibility')
 if visibility=='shared' and not can_publish_shared(user): raise HTTPException(403,'Only librarian/admin can publish')
 if file.content_type not in ALLOWED: raise HTTPException(415,'Content type not allowed')
 did=str(uuid.uuid4()); key=f'{did}/{uuid.uuid4().hex}'; digest=hashlib.sha256(); size=0
 with tempfile.SpooledTemporaryFile(max_size=2*1024*1024) as tmp:
  while True:
   chunk=file.file.read(1024*1024)
   if not chunk: break
   size+=len(chunk)
   if size>MAX_BYTES: raise HTTPException(413,'File too large')
   digest.update(chunk);tmp.write(chunk)
  if not size: raise HTTPException(400,'Empty file')
  tmp.seek(0)
  try:S3.put_object(BUCKET,key,tmp,size,content_type=file.content_type)
  except Exception as e: raise HTTPException(503,'Object storage unavailable') from e
 try:
  with db() as c:
   c.execute('INSERT INTO documents(id,title,original_name,object_key,mime_type,size_bytes,sha256,owner_id,visibility) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',(did,title or file.filename or 'Document',file.filename or 'upload',key,file.content_type,size,digest.hexdigest(),user['sub'],visibility))
   c.execute('INSERT INTO audit_events(actor,action,document_id,details) VALUES (%s,%s,%s,%s)',(user['sub'],'upload',did,Jsonb({'size':size})))
 except Exception as e:
  try:S3.remove_object(BUCKET,key)
  except Exception:pass
  raise HTTPException(500,'Could not save metadata') from e
 return {'id':did,'title':title or file.filename,'visibility':visibility,'size':size}

@app.get('/api/documents')
def listing(q:str=Query(default=''),user=Depends(current_user)):
 with db() as c: rows=c.execute('SELECT id,title,original_name,mime_type,size_bytes,owner_id,visibility,created_at FROM documents WHERE title ILIKE %s OR description ILIKE %s ORDER BY created_at DESC',(f'%{q}%',f'%{q}%')).fetchall()
 return [r for r in rows if can_read(r,user)]

@app.get('/api/documents/{did}')
def detail(did:str,user=Depends(current_user)):
 with db() as c:r=c.execute('SELECT id,title,original_name,mime_type,size_bytes,owner_id,visibility,created_at FROM documents WHERE id=%s',(did,)).fetchone()
 if not r: raise HTTPException(404,'Not found')
 if not can_read(r,user): raise HTTPException(403,'Forbidden')
 return r

@app.get('/api/documents/{did}/download')
def download(did:str,user=Depends(current_user)):
 with db() as c:r=c.execute('SELECT * FROM documents WHERE id=%s',(did,)).fetchone()
 if not r: raise HTTPException(404,'Not found')
 if not can_read(r,user): raise HTTPException(403,'Forbidden')
 try:obj=S3.get_object(BUCKET,r['object_key'])
 except Exception as e: raise HTTPException(404,'Object missing') from e
 audit(user['sub'],'download',did)
 return StreamingResponse(obj,media_type=r['mime_type'],headers={'Content-Disposition':'attachment; filename="document"'})

@app.patch('/api/documents/{did}/visibility')
def visibility(did:str,value:str,user=Depends(require('librarian','admin'))):
 if value not in {'private','shared'}: raise HTTPException(400,'Invalid visibility')
 with db() as c:
  r=c.execute('UPDATE documents SET visibility=%s,updated_at=now() WHERE id=%s RETURNING id',(value,did)).fetchone()
  if not r: raise HTTPException(404,'Not found')
  c.execute('INSERT INTO audit_events(actor,action,document_id,details) VALUES (%s,%s,%s,%s)',(user['sub'],'visibility_change',did,Jsonb({'visibility':value})))
 return {'id':did,'visibility':value}

@app.delete('/api/documents/{did}')
def delete(did:str,user=Depends(require('librarian','admin'))):
 with db() as c:
  r=c.execute('SELECT object_key FROM documents WHERE id=%s',(did,)).fetchone()
  if not r: raise HTTPException(404,'Not found')
  c.execute('DELETE FROM documents WHERE id=%s',(did,));c.execute('INSERT INTO audit_events(actor,action,document_id) VALUES (%s,%s,%s)',(user['sub'],'delete',did))
 try:S3.remove_object(BUCKET,r['object_key'])
 except Exception:pass
 return {'deleted':did}

@app.get('/api/audit')
def audit_list(user=Depends(require('admin'))):
 with db() as c:return c.execute('SELECT id,actor,action,document_id,details,created_at FROM audit_events ORDER BY created_at DESC LIMIT 200').fetchall()
