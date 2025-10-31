from datetime import datetime
from src.event_service.event_model import eventModel
from src.event_service.event_schema import eventCreate

def test_text_highlight_event():
    event_data = eventCreate(
        when=datetime.now(),
        source="test_source",
        type="text-highlight",
        payload={"content": "important"},
        user="Alice"
    )
    model = eventModel(event_data.when, event_data.source, event_data.type, event_data.payload, event_data.user)
    result = model.whatEvent(event_data)
    assert "highlighted text" in result
    assert "important" in result

def test_link_out_event():
    event_data = eventCreate(
        when=datetime.now(),
        source="test_source",
        type="link-out",
        payload={"url": "https://example.com"},
        user="Bob"
    )
    model = eventModel(event_data.when, event_data.source, event_data.type, event_data.payload, event_data.user)
    result = model.whatEvent(event_data)
    assert "clicked link" in result
    assert "example.com" in result

def test_unknown_event_type():
    event_data = eventCreate(
        when=datetime.now(),
        source="test_source",
        type="scroll",
        payload={},
        user="Charlie"
    )
    model = eventModel(event_data.when, event_data.source, event_data.type, event_data.payload, event_data.user)
    result = model.whatEvent(event_data)
    assert "unknown event type" in result
    assert "scroll" in result
