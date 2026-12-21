from access import can_read, can_publish_shared


def doc(owner="alice", visibility="private"):
    return {"owner_id": owner, "visibility": visibility}


def user(sub="alice", *roles):
    return {"sub": sub, "roles": list(roles)}


def test_owner_can_read_private_document():
    assert can_read(doc(), user("alice"))


def test_other_reader_cannot_read_private_document():
    assert not can_read(doc(), user("bob", "reader"))


def test_any_authenticated_reader_can_read_shared_document():
    assert can_read(doc(visibility="shared"), user("bob", "reader"))


def test_librarian_can_read_private_document():
    assert can_read(doc(), user("bob", "librarian"))


def test_admin_can_read_private_document():
    assert can_read(doc(), user("bob", "admin"))


def test_reader_cannot_publish_shared_document():
    assert not can_publish_shared(user("alice", "reader"))


def test_librarian_and_admin_can_publish_shared_document():
    assert can_publish_shared(user("alice", "librarian"))
    assert can_publish_shared(user("alice", "admin"))
