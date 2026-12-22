import json
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit

import pytest

from activitysmith import ActivitySmith
from activitysmith_openapi.models.live_activity_stream_put_response import LiveActivityStreamPutResponse
from activitysmith_openapi.models.push_notification_response import PushNotificationResponse
from activitysmith_openapi.models.scheduled_send_accepted_response import ScheduledSendAcceptedResponse
from activitysmith_openapi.models.scheduled_send_cancel_response import ScheduledSendCancelResponse
from activitysmith_openapi.models.scheduled_send_detail_response import ScheduledSendDetailResponse
from activitysmith_openapi.models.scheduled_send_list_response import ScheduledSendListResponse
from activitysmith_openapi.rest import RESTClientObject, RESTResponse


class FakeHTTPResponse:
    def __init__(self, status, body):
        self.status = status
        self.reason = "Accepted" if status == 202 else "OK"
        self.data = json.dumps(body).encode("utf-8")
        self.headers = {"content-type": "application/json; charset=utf-8"}


KINDS = {
    ("POST", "/push-notification"): "push_notification",
    ("PUT", "/live-activity/stream/deploy"): "live_activity_stream_set",
    ("DELETE", "/live-activity/stream/deploy"): "live_activity_stream_end",
}


def _scheduled_send(schedule_id, kind="push_notification", status="scheduled", stream_key=None):
    return {
        "schedule_id": schedule_id,
        "kind": kind,
        "status": status,
        "status_reason": "cancelled_by_request" if status == "cancelled" else None,
        "send_at": "2027-01-05T09:00:00.000Z",
        "stream_key": stream_key,
        "request": {"title": "Standup in 5 minutes"},
        "result": None,
        "created_at": "2027-01-04T09:00:00.000Z",
        "finished_at": "2027-01-04T10:00:00.000Z" if status == "cancelled" else None,
    }


def _fake_api_response(method, path, query, body):
    kind = KINDS.get((method, path))
    if kind and body and ("send_at" in body or "send_in_seconds" in body):
        stream_key = None if kind == "push_notification" else "deploy"
        return 202, {
            "success": True,
            "scheduled": True,
            **_scheduled_send("sch_abc123", kind=kind, stream_key=stream_key),
            "message": "Scheduled for 2027-01-05T09:00:00.000Z",
        }
    if method == "POST" and path == "/push-notification":
        return 200, {
            "success": True,
            "notification_id": "Xk3pQ8mV2nR7tL9wB4yZ",
            "devices_notified": 1,
            "timestamp": "2027-01-04T09:00:00Z",
        }
    if method == "PUT" and path == "/live-activity/stream/deploy":
        return 200, {
            "success": True,
            "operation": "started",
            "stream_key": "deploy",
            "activity_id": "act_1",
            "devices_notified": 1,
            "timestamp": "2027-01-04T09:00:00Z",
        }
    if method == "GET" and path == "/scheduled":
        return 200, {
            "scheduled": [_scheduled_send("sch_abc123")],
            "meta": {"total": 3, "limit": 1, "offset": 0, "has_more": True, "next_offset": 1},
            "server_time": "2027-01-04T09:30:00.000Z",
        }
    if method == "GET" and path == "/scheduled/sch_abc123":
        return 200, {**_scheduled_send("sch_abc123"), "server_time": "2027-01-04T09:30:00.000Z"}
    if method == "DELETE" and path == "/scheduled/sch_abc123":
        return 200, {"success": True, **_scheduled_send("sch_abc123", status="cancelled")}
    raise AssertionError(f"unexpected request {method} {path}")


@pytest.fixture
def transport(monkeypatch):
    """Mock the HTTP layer below the generated client, so nothing reaches the network."""
    sent = []

    def request(self, method, url, headers=None, body=None, post_params=None, _request_timeout=None):
        parsed = urlsplit(url)
        path = parsed.path.split("/api", 1)[1]
        query = parse_qs(parsed.query)
        sent.append({"method": method, "path": path, "query": query, "raw_query": parsed.query, "body": body})
        status, response = _fake_api_response(method, path, query, body)
        return RESTResponse(FakeHTTPResponse(status, response))

    monkeypatch.setattr(RESTClientObject, "request", request)
    return sent


def _utc(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def test_push_send_at_string_returns_scheduled_send(transport):
    activitysmith = ActivitySmith(api_key="test")

    result = activitysmith.notifications.send(
        title="Standup in 5 minutes",
        send_at="2027-01-05T09:00:00Z",
    )

    assert [(r["method"], r["path"]) for r in transport] == [("POST", "/push-notification")]
    body = transport[0]["body"]
    assert body["title"] == "Standup in 5 minutes"
    assert _utc(body["send_at"]) == datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)
    assert "send_in_seconds" not in body
    assert isinstance(result, ScheduledSendAcceptedResponse)
    assert result.schedule_id == "sch_abc123"
    assert result.scheduled is True
    assert result.kind == "push_notification"
    assert result.status == "scheduled"


def test_push_send_at_aware_datetime_is_sent_as_utc(transport):
    activitysmith = ActivitySmith(api_key="test")
    bangkok = timezone(timedelta(hours=7))

    result = activitysmith.notifications.send(
        {"title": "Standup in 5 minutes", "channels": ["team"]},
        send_at=datetime(2027, 1, 5, 16, 0, tzinfo=bangkok),
    )

    body = transport[0]["body"]
    assert body["target"] == {"channels": ["team"]}
    assert body["send_at"].endswith(("Z", "+00:00"))
    assert _utc(body["send_at"]) == datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)
    assert result.schedule_id == "sch_abc123"


def test_push_users_go_out_as_target_users(transport):
    activitysmith = ActivitySmith(api_key="test")

    result = activitysmith.notifications.send(
        title="Deploy finished",
        users=["alex@example.com", "sam@example.com"],
    )

    assert transport[0]["body"] == {
        "title": "Deploy finished",
        "target": {"users": ["alex@example.com", "sam@example.com"]},
    }
    assert isinstance(result, PushNotificationResponse)


def test_push_scheduled_with_users(transport):
    activitysmith = ActivitySmith(api_key="test")

    result = activitysmith.notifications.send(
        title="Standup in 5 minutes",
        users=["alex@example.com"],
        send_at=datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc),
    )
    activitysmith.notifications.send(
        {"title": "Standup in 5 minutes", "target": {"users": ["alex@example.com"]}},
        send_in_seconds=600,
    )

    first, second = transport[0]["body"], transport[1]["body"]
    assert first["target"] == {"users": ["alex@example.com"]}
    assert "channels" not in first["target"]
    assert _utc(first["send_at"]) == datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)
    assert second == {
        "title": "Standup in 5 minutes",
        "target": {"users": ["alex@example.com"]},
        "send_in_seconds": 600,
    }
    assert isinstance(result, ScheduledSendAcceptedResponse)
    assert result.schedule_id == "sch_abc123"


def test_push_users_with_channels_raise_before_request(transport):
    activitysmith = ActivitySmith(api_key="test")

    with pytest.raises(ValueError, match="send either channels or users, not both"):
        activitysmith.notifications.send(
            title="Standup in 5 minutes",
            users=["alex@example.com"],
            channels=["team"],
            send_in_seconds=600,
        )
    assert transport == []


def test_push_empty_users_raise_before_request(transport):
    activitysmith = ActivitySmith(api_key="test")

    with pytest.raises(ValueError, match="users must contain at least one email"):
        activitysmith.notifications.send(title="Standup in 5 minutes", users=[], send_in_seconds=600)
    with pytest.raises(ValueError, match="users must contain at least one email"):
        activitysmith.notifications.send(title="Standup in 5 minutes", target={"users": []})
    assert transport == []


def test_push_send_at_inside_dict_request(transport):
    activitysmith = ActivitySmith(api_key="test")

    result = activitysmith.notifications.send_push_notification(
        {"title": "Standup in 5 minutes", "send_at": datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)}
    )

    assert _utc(transport[0]["body"]["send_at"]) == datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)
    assert isinstance(result, ScheduledSendAcceptedResponse)


def test_push_send_in_seconds_returns_scheduled_send(transport):
    activitysmith = ActivitySmith(api_key="test")

    result = activitysmith.notifications.send(title="Build finished?", send_in_seconds=600)

    assert transport[0]["body"] == {"title": "Build finished?", "send_in_seconds": 600}
    assert isinstance(result, ScheduledSendAcceptedResponse)
    assert result.schedule_id == "sch_abc123"


def test_push_without_timing_still_sends_now(transport):
    activitysmith = ActivitySmith(api_key="test")

    result = activitysmith.notifications.send(title="Deploy finished")

    assert transport[0]["body"] == {"title": "Deploy finished"}
    assert isinstance(result, PushNotificationResponse)
    assert result.notification_id == "Xk3pQ8mV2nR7tL9wB4yZ"


def test_stream_schedules_update(transport):
    activitysmith = ActivitySmith(api_key="test")

    result = activitysmith.live_activities.stream(
        "deploy",
        title="Deploying",
        type="segmented_progress",
        number_of_steps=3,
        current_step=2,
        send_in_seconds=300,
    )
    alias = activitysmith.live_activities.reconcile_live_activity_stream(
        "deploy",
        {"content_state": {"title": "Deploying", "type": "progress", "percentage": 50}},
        send_at="2027-01-05T09:00:00Z",
    )

    assert [(r["method"], r["path"]) for r in transport] == [
        ("PUT", "/live-activity/stream/deploy"),
        ("PUT", "/live-activity/stream/deploy"),
    ]
    assert transport[0]["body"]["send_in_seconds"] == 300
    assert transport[0]["body"]["content_state"]["current_step"] == 2
    assert _utc(transport[1]["body"]["send_at"]) == datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)
    for scheduled in (result, alias):
        assert isinstance(scheduled, ScheduledSendAcceptedResponse)
        assert scheduled.schedule_id == "sch_abc123"
        assert scheduled.kind == "live_activity_stream_set"
        assert scheduled.stream_key == "deploy"


def test_stream_without_timing_still_updates_now(transport):
    activitysmith = ActivitySmith(api_key="test")

    result = activitysmith.live_activities.stream("deploy", title="Deploying", type="progress", percentage=10)

    assert "send_at" not in transport[0]["body"]
    assert isinstance(result, LiveActivityStreamPutResponse)


def test_end_stream_schedules_end_without_other_fields(transport):
    activitysmith = ActivitySmith(api_key="test")

    result = activitysmith.live_activities.end_stream("deploy", send_in_seconds=3600)
    alias = activitysmith.live_activities.end_live_activity_stream(
        "deploy",
        send_at=datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc),
        title="Deploy done",
    )

    assert [(r["method"], r["path"]) for r in transport] == [
        ("DELETE", "/live-activity/stream/deploy"),
        ("DELETE", "/live-activity/stream/deploy"),
    ]
    assert transport[0]["body"] == {"send_in_seconds": 3600}
    assert transport[1]["body"]["content_state"]["title"] == "Deploy done"
    assert _utc(transport[1]["body"]["send_at"]) == datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)
    for scheduled in (result, alias):
        assert isinstance(scheduled, ScheduledSendAcceptedResponse)
        assert scheduled.schedule_id == "sch_abc123"
        assert scheduled.kind == "live_activity_stream_end"


@pytest.mark.parametrize(
    "call",
    [
        lambda a: a.notifications.send(title="Hi", send_at="2027-01-05T09:00:00Z", send_in_seconds=60),
        lambda a: a.notifications.send({"title": "Hi", "send_at": "2027-01-05T09:00:00Z"}, send_in_seconds=60),
        lambda a: a.live_activities.stream("deploy", title="Hi", send_at="2027-01-05T09:00:00Z", send_in_seconds=60),
        lambda a: a.live_activities.end_stream("deploy", send_at="2027-01-05T09:00:00Z", send_in_seconds=60),
    ],
)
def test_both_timing_fields_raise_before_request(transport, call):
    activitysmith = ActivitySmith(api_key="test")

    with pytest.raises(ValueError, match="send either send_at or send_in_seconds, not both"):
        call(activitysmith)
    assert transport == []


@pytest.mark.parametrize(
    "call",
    [
        lambda a, at: a.notifications.send(title="Hi", send_at=at),
        lambda a, at: a.notifications.send({"title": "Hi", "send_at": at}),
        lambda a, at: a.live_activities.stream("deploy", title="Hi", send_at=at),
        lambda a, at: a.live_activities.end_stream("deploy", send_at=at),
    ],
)
def test_naive_datetime_is_rejected_before_request(transport, call):
    activitysmith = ActivitySmith(api_key="test")

    with pytest.raises(ValueError, match="send_at needs a time zone"):
        call(activitysmith, datetime(2027, 1, 5, 9, 0))
    assert transport == []


def test_scheduled_list_sends_query_and_returns_page(transport):
    activitysmith = ActivitySmith(api_key="test")

    everything = activitysmith.scheduled.list()
    page = activitysmith.scheduled.list(
        status="scheduled",
        kind="live_activity_stream_set",
        stream_key="deploy",
        limit=1,
        offset=0,
    )
    alias = activitysmith.scheduled.list_scheduled_sends(status="scheduled", limit=1)

    assert [(r["method"], r["path"], r["body"]) for r in transport] == [
        ("GET", "/scheduled", None),
        ("GET", "/scheduled", None),
        ("GET", "/scheduled", None),
    ]
    assert transport[0]["raw_query"] == ""
    assert transport[1]["query"] == {
        "status": ["scheduled"],
        "kind": ["live_activity_stream_set"],
        "stream_key": ["deploy"],
        "limit": ["1"],
        "offset": ["0"],
    }
    assert transport[2]["query"] == {"status": ["scheduled"], "limit": ["1"]}
    for result in (everything, page, alias):
        assert isinstance(result, ScheduledSendListResponse)
        assert [item.schedule_id for item in result.scheduled] == ["sch_abc123"]
        assert result.meta.has_more is True
        assert result.meta.next_offset == 1


@pytest.mark.parametrize("fields", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_scheduled_list_rejects_invalid_query_before_request(transport, fields):
    activitysmith = ActivitySmith(api_key="test")

    with pytest.raises(ValueError):
        activitysmith.scheduled.list(**fields)
    assert transport == []


def test_scheduled_get_and_cancel(transport):
    activitysmith = ActivitySmith(api_key="test")

    found = activitysmith.scheduled.get("sch_abc123")
    found_alias = activitysmith.scheduled.get_scheduled_send("sch_abc123")
    cancelled = activitysmith.scheduled.cancel("sch_abc123")
    cancelled_alias = activitysmith.scheduled.cancel_scheduled_send("sch_abc123")

    assert [(r["method"], r["path"], r["body"]) for r in transport] == [
        ("GET", "/scheduled/sch_abc123", None),
        ("GET", "/scheduled/sch_abc123", None),
        ("DELETE", "/scheduled/sch_abc123", None),
        ("DELETE", "/scheduled/sch_abc123", None),
    ]
    for result in (found, found_alias):
        assert isinstance(result, ScheduledSendDetailResponse)
        assert result.schedule_id == "sch_abc123"
        assert result.status == "scheduled"
        assert result.server_time is not None
    for result in (cancelled, cancelled_alias):
        assert isinstance(result, ScheduledSendCancelResponse)
        assert result.schedule_id == "sch_abc123"
        assert result.status == "cancelled"
        assert result.status_reason == "cancelled_by_request"


def test_scheduled_get_rejects_empty_id(transport):
    activitysmith = ActivitySmith(api_key="test")

    with pytest.raises(ValueError):
        activitysmith.scheduled.get("")
    with pytest.raises(ValueError):
        activitysmith.scheduled.cancel("")
    assert transport == []
