from pipeline.transform import transform

def make_record(**overrides):
    record = {                              # inside the function, indented
        "albumId": 1,
        "id": 1,
        "title": "a title",
        "url": "https://example.com/1",
        "thumbnailUrl": "https://example.com/t1",
    }
    record.update(overrides)
    return record
def test_transform_returns_tuple_in_column_order():
    rows, rejected = transform([make_record(id=7, albumId=2, title="hello", url="u")])
    
        
    assert rows == [(7, 2, "hello", "u")]
    assert rejected == []
    
def test_transform_rejects_record_with_missing_field():
    bad = make_record()
    del bad["title"]

    rows, rejected = transform([bad, make_record(id=2)])
    print(rows)
    print(rejected)

    assert len(rows) == 1
    assert len(rejected) == 1
    assert "KeyError" in rejected[0]["error"]
    
def test_transform_rejects_none_record():
    rows, rejected = transform([None])

    assert rows == []
    assert len(rejected) == 1
    assert "TypeError" in rejected[0]["error"]


def test_transform_empty_input():
    rows, rejected = transform([])

    assert rows == []
    assert rejected == []