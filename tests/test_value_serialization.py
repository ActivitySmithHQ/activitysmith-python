import json
from copy import deepcopy
from urllib.parse import parse_qs, urlsplit

import pytest

from activitysmith import ActivitySmith
from activitysmith.client import content_state, metric
from activitysmith_openapi.api_client import ApiClient
from activitysmith_openapi.models.account_device_list_response import AccountDeviceListResponse
from activitysmith_openapi.models.push_notification_dismiss_response import PushNotificationDismissResponse
from activitysmith_openapi.rest import RESTClientObject, RESTResponse
from activitysmith_openapi.models.activity_metric_value import ActivityMetricValue
from activitysmith_openapi.models.metric_value_update_request_value import MetricValueUpdateRequestValue
from activitysmith_openapi.models.metric_value_update_request import MetricValueUpdateRequest


class RequestCaptured(Exception):
    pass


@pytest.fixture
def requests(monkeypatch):
    captured = []

    def capture(self, method, url, header_params=None, body=None, post_params=None, **kwargs):
        captured.append(body)
        raise RequestCaptured

    monkeypatch.setattr(ApiClient, "call_api", capture)
    return captured


@pytest.mark.parametrize("value", [0, 42, 3.5, "Healthy"])
@pytest.mark.parametrize("method", ["start", "update", "end", "stream", "end_stream"])
@pytest.mark.parametrize("form", ["dict", "named", "helper", "wrapped"])
def test_live_activity_metric_serializes_native_values(requests, value, method, form):
    activitysmith = ActivitySmith(api_key="test")
    state = {"title": "Status", "type": "stats", "metrics": [{"label": "Value", "value": value}]}
    if form == "wrapped":
        state["metrics"][0]["value"] = ActivityMetricValue(value)
    if form == "helper":
        state = content_state("Status", type="stats", metrics=[metric("Value", value)])
    original = deepcopy(state)
    request = {"content_state": state}
    if method in ("update", "end"):
        request["activity_id"] = "activity-1"
    args = ["status"] if method in ("stream", "end_stream") else []
    with pytest.raises(RequestCaptured):
        if form == "named":
            kwargs = dict(state)
            if method in ("update", "end"):
                kwargs["activity_id"] = "activity-1"
            getattr(activitysmith.live_activities, method)(*args, **kwargs)
        else:
            getattr(activitysmith.live_activities, method)(*args, request)
    assert requests[-1]["content_state"]["metrics"][0]["value"] == value
    assert state == original


@pytest.mark.parametrize("value", [0, 42, 3.5, "Healthy"])
@pytest.mark.parametrize("form", ["scalar", "dict", "wrapped", "model", "legacy"])
def test_widget_metric_serializes_native_values(requests, value, form):
    activitysmith = ActivitySmith(api_key="test")
    request = {"value": value, "timestamp": "2026-09-15T00:00:00Z"}
    if form == "wrapped":
        request["value"] = MetricValueUpdateRequestValue(value)
    if form == "model":
        request = MetricValueUpdateRequest(value=MetricValueUpdateRequestValue(value))
    original = deepcopy(request)
    with pytest.raises(RequestCaptured):
        if form == "scalar":
            activitysmith.metrics.update("status", value)
        elif form == "legacy":
            activitysmith.metrics.update_metric_value("status", request)
        else:
            activitysmith.metrics.update("status", request)
    assert requests[-1]["value"] == value
    assert request == original


@pytest.mark.parametrize("value", [True, [], {}])
def test_invalid_metric_values_do_not_reach_transport(requests, value):
    activitysmith = ActivitySmith(api_key="test")
    with pytest.raises(ValueError):
        activitysmith.metrics.update("status", value)
    assert requests == []


@pytest.mark.parametrize("method", ["update", "end"])
@pytest.mark.parametrize("tags", [None, ["billing"], []])
@pytest.mark.parametrize("form", ["dict", "named"])
def test_legacy_tags_serialized(requests, method, tags, form):
    client = ActivitySmith(api_key="test")
    fields = {"activity_id": "activity-1", "content_state": {"title": "Job"}}
    if tags is not None:
        fields["tags"] = tags
    with pytest.raises(RequestCaptured):
        if form == "named":
            getattr(client.live_activities, method)(**fields)
        else:
            getattr(client.live_activities, method)(fields)
    assert ("tags" in requests[-1]) == (tags is not None)
    if tags is not None:
        assert requests[-1]["tags"] == tags


@pytest.mark.parametrize("method", ["send", "start", "update", "end", "stream", "end_stream"])
@pytest.mark.parametrize("metadata", [None, {}, {"order": "382", "ready": False, "count": 0, "empty": "", "ratio": 1.25}])
@pytest.mark.parametrize("form", ["dict", "named"])
def test_metadata_serialization(requests, method, metadata, form):
    client = ActivitySmith(api_key="test")
    fields = {"title": "Job"} if method == "send" else {"content_state": {"title": "Job", "type": "progress"}}
    if method in ("update", "end"):
        fields["activity_id"] = "activity-1"
    if metadata is not None:
        fields["metadata"] = metadata
    resource = client.notifications if method == "send" else client.live_activities
    args = ["job"] if method in ("stream", "end_stream") else []
    with pytest.raises(RequestCaptured):
        if form == "named":
            getattr(resource, method)(*args, **fields)
        else:
            getattr(resource, method)(*args, fields)
    body = requests[-1]
    assert ("metadata" in body) == (metadata is not None)
    if metadata is not None:
        assert body["metadata"] == metadata
        assert body["metadata"].get("ready", False) is False
    assert "metadata" not in body.get("content_state", {})


@pytest.mark.parametrize("url", ["http://example.com", "https://example.com", "shortcuts://run-shortcut?name=Test", "spotify://", "spotify:track:123"])
def test_external_push_urls(requests, url):
    client = ActivitySmith(api_key="test")
    with pytest.raises(RequestCaptured):
        client.notifications.send(title="Job", redirection=url, actions=[{"title":"Open", "type":"open_url", "url":url}])
    assert requests[-1]["redirection"] == url
    assert requests[-1]["actions"][0]["url"] == url

@pytest.mark.parametrize("tags", [None, [], ["finished"]])
def test_end_stream_tags(requests, tags):
    client = ActivitySmith(api_key="test")
    with pytest.raises(RequestCaptured):
        client.live_activities.end_stream("job", tags=tags, metadata={})
    assert ("tags" in requests[-1]) == (tags is not None)
    if tags is not None:
        assert requests[-1]["tags"] == tags
    assert requests[-1]["metadata"] == {}


@pytest.mark.parametrize("value", ["$1,240", "0007", "", 0, -12.75])
@pytest.mark.parametrize("method", ["start", "update", "end", "stream", "end_stream"])
@pytest.mark.parametrize("form", ["dict", "named", "helper"])
def test_prominent_value_serializes_without_losing_format(requests, value, method, form):
    activitysmith = ActivitySmith(api_key="test")
    state = content_state("Revenue", type="value", value=value)
    request = {"content_state": state}
    if method in ("update", "end"):
        request["activity_id"] = "activity-1"
    args = ["revenue"] if method in ("stream", "end_stream") else []
    with pytest.raises(RequestCaptured):
        if form == "named":
            kwargs = dict(state)
            if method in ("update", "end"):
                kwargs["activity_id"] = "activity-1"
            getattr(activitysmith.live_activities, method)(*args, **kwargs)
        else:
            getattr(activitysmith.live_activities, method)(*args, request)
    assert requests[-1]["content_state"]["value"] == value
    assert isinstance(requests[-1]["content_state"]["value"], str) == isinstance(value, str)


@pytest.mark.parametrize("form", ["dict", "named"])
def test_push_icon_serialization(requests, form):
    client = ActivitySmith(api_key="test")
    fields = {"title": "New Download", "icon": "https://cdn.example.com/avatar.png"}
    with pytest.raises(RequestCaptured):
        if form == "named":
            client.notifications.send(**fields)
        else:
            client.notifications.send(fields)
    assert requests[-1]["icon"] == "https://cdn.example.com/avatar.png"


@pytest.mark.parametrize("level", ["passive", "active", "time-sensitive"])
@pytest.mark.parametrize("form", ["dict", "named", "constant"])
def test_push_interruption_level_serialization(requests, level, form):
    from activitysmith import PushInterruptionLevel

    client = ActivitySmith(api_key="test")
    if form == "constant":
        level = {"passive": PushInterruptionLevel.PASSIVE, "active": PushInterruptionLevel.ACTIVE,
                 "time-sensitive": PushInterruptionLevel.TIME_SENSITIVE}[level]
    fields = {"title": "Deploy", "interruption_level": level}
    with pytest.raises(RequestCaptured):
        if form == "dict":
            client.notifications.send(fields)
        else:
            client.notifications.send(**fields)
    assert requests[-1]["interruption_level"] == level


def test_push_interruption_level_omitted_by_default(requests):
    client = ActivitySmith(api_key="test")
    with pytest.raises(RequestCaptured):
        client.notifications.send(title="Deploy")
    assert "interruption_level" not in requests[-1]


@pytest.mark.parametrize("level", ["critical", "timeSensitive", "default"])
def test_push_rejects_unsupported_interruption_level(requests, level):
    client = ActivitySmith(api_key="test")
    with pytest.raises(ValueError, match="interruption_level must be passive, active, or time-sensitive"):
        client.notifications.send(title="Outage", interruption_level=level)
    assert requests == []


@pytest.mark.parametrize("method", ["send", "start", "update", "end", "stream", "end_stream"])
@pytest.mark.parametrize("sound", ["chime", "default", "none"])
@pytest.mark.parametrize("form", ["dict", "named", "legacy"])
def test_sound_serialization(requests, method, sound, form):
    client = ActivitySmith(api_key="test")
    fields = {"title": "Deploy"} if method == "send" else {"content_state": {"title": "Deploy", "type": "progress"}}
    if method in ("update", "end"):
        fields["activity_id"] = "activity-1"
    fields["sound"] = sound
    resource = client.notifications if method == "send" else client.live_activities
    legacy = {
        "send": "send_push_notification",
        "start": "start_live_activity",
        "update": "update_live_activity",
        "end": "end_live_activity",
        "stream": "reconcile_live_activity_stream",
        "end_stream": "end_live_activity_stream",
    }
    args = ["deploy"] if method in ("stream", "end_stream") else []
    with pytest.raises(RequestCaptured):
        if form == "named":
            getattr(resource, method)(*args, **fields)
        elif form == "legacy":
            getattr(resource, legacy[method])(*args, **fields)
        else:
            getattr(resource, method)(*args, fields)
    assert requests[-1]["sound"] == sound
    assert "sound" not in requests[-1].get("content_state", {})


@pytest.mark.parametrize("method", ["send", "start", "update", "end", "stream", "end_stream"])
def test_sound_omitted_by_default(requests, method):
    client = ActivitySmith(api_key="test")
    fields = {"title": "Deploy"} if method == "send" else {"content_state": {"title": "Deploy", "type": "progress"}}
    if method in ("update", "end"):
        fields["activity_id"] = "activity-1"
    resource = client.notifications if method == "send" else client.live_activities
    args = ["deploy"] if method in ("stream", "end_stream") else []
    with pytest.raises(RequestCaptured):
        getattr(resource, method)(*args, **fields)
    assert "sound" not in requests[-1]


RELEVANCE_LEGACY = {
    "start": "start_live_activity",
    "update": "update_live_activity",
    "stream": "reconcile_live_activity_stream",
}


@pytest.mark.parametrize("method", ["start", "update", "stream"])
@pytest.mark.parametrize("score", [80, 0, 42.5])
@pytest.mark.parametrize("form", ["dict", "named", "legacy"])
def test_relevance_score_serialization(requests, method, score, form):
    client = ActivitySmith(api_key="test")
    fields = {"content_state": {"title": "Deploy", "type": "progress"}, "relevance_score": score}
    if method == "update":
        fields["activity_id"] = "activity-1"
    args = ["deploy"] if method == "stream" else []
    resource = client.live_activities
    with pytest.raises(RequestCaptured):
        if form == "named":
            getattr(resource, method)(*args, **fields)
        elif form == "legacy":
            getattr(resource, RELEVANCE_LEGACY[method])(*args, **fields)
        else:
            getattr(resource, method)(*args, fields)
    assert requests[-1]["relevance_score"] == score
    assert "relevance_score" not in requests[-1].get("content_state", {})


@pytest.mark.parametrize("method", ["start", "update", "stream"])
def test_relevance_score_omitted_by_default(requests, method):
    client = ActivitySmith(api_key="test")
    fields = {"content_state": {"title": "Deploy", "type": "progress"}}
    if method == "update":
        fields["activity_id"] = "activity-1"
    args = ["deploy"] if method == "stream" else []
    with pytest.raises(RequestCaptured):
        getattr(client.live_activities, method)(*args, **fields)
    assert "relevance_score" not in requests[-1]


def test_push_replace_serialization(requests):
    activitysmith = ActivitySmith(api_key="test")
    with pytest.raises(RequestCaptured):
        activitysmith.notifications.replace(
            "Xk3pQ8mV2nR7tL9wB4yZ",
            title="Answered from desk",
            metadata={"attempts": 0, "resolved": False, "note": ""},
            tags=[],
        )
    assert requests[-1] == {
        "title": "Answered from desk",
        "metadata": {"attempts": 0, "resolved": False, "note": ""},
        "tags": [],
    }


def test_push_response_ignores_unknown_fields():
    from activitysmith_openapi.models.push_notification_response import PushNotificationResponse

    response = PushNotificationResponse.from_json(
        '{"success": true, "notification_id": "pn1", "devices_targeted": 2, "future_field": 1, "timestamp": "2026-10-12T00:00:00Z"}'
    )
    assert response.notification_id == "pn1"
    assert response.devices_targeted == 2



def test_metric_create_serializes_definition(monkeypatch):
    captured = []

    def capture(self, method, url, header_params=None, body=None, post_params=None, **kwargs):
        captured.append((method, url, body))
        raise RequestCaptured

    monkeypatch.setattr(ApiClient, "call_api", capture)
    activitysmith = ActivitySmith(api_key="test")

    with pytest.raises(RequestCaptured):
        activitysmith.metrics.create("mrr", label="MRR", format="currency", currency_code="USD")
    with pytest.raises(RequestCaptured):
        activitysmith.metrics.create("latency", {"format": "unit", "unit": "ms"}, unit_spacing="space")
    with pytest.raises(RequestCaptured):
        activitysmith.metrics.create("deploy.success_rate")

    assert [(method, url.rsplit("/api", 1)[1]) for method, url, _ in captured] == [
        ("PUT", "/metrics/mrr"),
        ("PUT", "/metrics/latency"),
        ("PUT", "/metrics/deploy.success_rate"),
    ]
    assert captured[0][2] == {"label": "MRR", "format": "currency", "currency_code": "USD"}
    assert captured[1][2] == {"format": "unit", "unit": "ms", "unit_spacing": "space"}
    assert captured[2][2] is None


class FakeHTTPResponse:
    def __init__(self, status, body):
        self.status = status
        self.reason = "OK"
        self.data = json.dumps(body).encode("utf-8")
        self.headers = {"content-type": "application/json; charset=utf-8"}


DEVICE = {
    "user_email": "owner@example.com",
    "device_id": "dev_1",
    "device_type": "ios",
    "is_active": True,
    "token_status": {"push": True, "start_live_activity": True},
    "app_version": "1.17.0",
    "device_name": "Work iPhone",
    "system_name": "iOS",
    "system_version": "27.0",
    "created_at": "2026-10-01T09:00:00Z",
    "updated_at": "2026-11-07T09:00:00Z",
}
INACTIVE_DEVICE = dict(
    DEVICE,
    device_id="dev_2",
    is_active=False,
    token_status={"push": False, "start_live_activity": False},
    device_name="Old iPad",
    system_name="iPadOS",
)


def _fake_api_response(method, path, query):
    if method == "POST" and path == "/push-notification":
        return {
            "success": True,
            "notification_id": "Xk3pQ8mV2nR7tL9wB4yZ",
            "devices_notified": 1,
            "timestamp": "2026-11-07T09:00:00Z",
        }
    if method == "POST" and path.startswith("/push-notification/") and path.endswith("/dismiss"):
        return {
            "success": True,
            "notification_id": path.split("/")[2],
            "dismissed_at": "2026-11-07T09:01:00Z",
        }
    if method == "GET" and path == "/account/devices":
        include_inactive = query.get("include_inactive") == ["true"]
        devices = [DEVICE, INACTIVE_DEVICE] if include_inactive else [DEVICE]
        return {
            "devices": devices,
            "meta": {
                "total": len(devices),
                "limit": int(query.get("limit", ["100"])[0]),
                "offset": 0,
                "has_more": False,
                "next_offset": None,
                "include_inactive": include_inactive,
            },
        }
    if method == "PUT" and path.startswith("/metrics/"):
        return {
            "metric": {
                "public_id": "met_1",
                "key": path.split("/")[2],
                "label": "MRR",
                "format": "currency",
                "currency_code": "USD",
                "unit": None,
                "unit_spacing": "none",
                "latest_value": None,
                "latest_value_at": None,
                "created_at": "2026-11-07T09:00:00Z",
                "updated_at": "2026-11-07T09:00:00Z",
            }
        }
    if method == "POST" and path.startswith("/metrics/") and path.endswith("/value"):
        return {"success": True}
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
        return RESTResponse(FakeHTTPResponse(200, _fake_api_response(method, path, query)))

    monkeypatch.setattr(RESTClientObject, "request", request)
    return sent


def test_push_dismiss_sends_post_and_returns_parsed_body(transport):
    activitysmith = ActivitySmith(api_key="test")

    result = activitysmith.notifications.dismiss("Xk3pQ8mV2nR7tL9wB4yZ")
    alias = activitysmith.notifications.dismiss_push_notification("Xk3pQ8mV2nR7tL9wB4yZ")

    assert [(r["method"], r["path"], r["body"]) for r in transport] == [
        ("POST", "/push-notification/Xk3pQ8mV2nR7tL9wB4yZ/dismiss", None),
        ("POST", "/push-notification/Xk3pQ8mV2nR7tL9wB4yZ/dismiss", None),
    ]
    assert isinstance(result, PushNotificationDismissResponse)
    assert result.success is True
    assert result.notification_id == "Xk3pQ8mV2nR7tL9wB4yZ"
    assert result.dismissed_at.isoformat() == "2026-11-07T09:01:00+00:00"
    assert alias == result


def test_push_dismiss_rejects_empty_notification_id(transport):
    activitysmith = ActivitySmith(api_key="test")
    with pytest.raises(ValueError):
        activitysmith.notifications.dismiss("")
    assert transport == []


def test_devices_list_sends_get_without_query(transport):
    activitysmith = ActivitySmith(api_key="test")

    result = activitysmith.devices.list()

    assert [(r["method"], r["path"], r["raw_query"], r["body"]) for r in transport] == [
        ("GET", "/account/devices", "", None),
    ]
    assert isinstance(result, AccountDeviceListResponse)
    assert [device.device_id for device in result.devices] == ["dev_1"]
    assert result.devices[0].token_status == {"push": True, "start_live_activity": True}
    assert result.meta.next_offset is None


def test_devices_list_sends_query_params(transport):
    activitysmith = ActivitySmith(api_key="test")

    result = activitysmith.devices.list(include_inactive=True, limit=10)
    activitysmith.devices.list_account_devices(limit=5, offset=10, include_inactive=False)

    assert transport[0]["method"] == "GET"
    assert transport[0]["path"] == "/account/devices"
    assert transport[0]["query"] == {"limit": ["10"], "include_inactive": ["true"]}
    assert transport[1]["query"] == {"limit": ["5"], "offset": ["10"], "include_inactive": ["false"]}
    assert [device.is_active for device in result.devices] == [True, False]
    assert result.meta.include_inactive is True


@pytest.mark.parametrize("fields", [{"limit": 0}, {"limit": 101}, {"offset": -1}, {"include_inactive": "yes"}])
def test_devices_list_rejects_invalid_query_before_transport(transport, fields):
    activitysmith = ActivitySmith(api_key="test")
    with pytest.raises(ValueError):
        activitysmith.devices.list(**fields)
    assert transport == []


def test_release_doc_examples_run_as_written(transport, capsys):
    activitysmith = ActivitySmith(api_key="test")

    sent = activitysmith.notifications.send(title="🙋 Agent needs your input", message="Approve the database migration?")
    activitysmith.notifications.dismiss(sent.notification_id)
    result = activitysmith.devices.list()
    for device in result.devices:
        print(device.device_name, device.system_name, device.is_active)
    activitysmith.devices.list(include_inactive=True)
    activitysmith.metrics.create("mrr", label="MRR", format="currency", currency_code="USD")
    activitysmith.metrics.update("mrr", 12450)

    assert [(r["method"], r["path"], r["raw_query"]) for r in transport] == [
        ("POST", "/push-notification", ""),
        ("POST", "/push-notification/Xk3pQ8mV2nR7tL9wB4yZ/dismiss", ""),
        ("GET", "/account/devices", ""),
        ("GET", "/account/devices", "include_inactive=true"),
        ("PUT", "/metrics/mrr", ""),
        ("POST", "/metrics/mrr/value", ""),
    ]
    assert transport[0]["body"] == {"title": "🙋 Agent needs your input", "message": "Approve the database migration?"}
    assert transport[4]["body"] == {"label": "MRR", "format": "currency", "currency_code": "USD"}
    assert transport[5]["body"] == {"value": 12450}
    assert capsys.readouterr().out == "Work iPhone iOS True\n"


@pytest.mark.parametrize("method", ["start", "update", "stream", "end_stream"])
@pytest.mark.parametrize("form", ["dict", "named", "helper"])
@pytest.mark.parametrize("kind", ["string", "datetime"])
def test_timer_window_serialization(requests, method, form, kind):
    from datetime import datetime, timezone

    start = "2026-11-19T01:00:00Z" if kind == "string" else datetime(2026, 11, 19, 1, 0, tzinfo=timezone.utc)
    end = "2026-11-19T02:00:00Z" if kind == "string" else datetime(2026, 11, 19, 2, 0, tzinfo=timezone.utc)
    client = ActivitySmith(api_key="test")
    state = {"title": "Nightly backup", "type": "timer", "timer_start_at": start, "timer_end_at": end}
    if form == "helper":
        state = content_state("Nightly backup", type="timer", timer_start_at=start, timer_end_at=end)
    args = ["backup"] if method in ("stream", "end_stream") else []
    with pytest.raises(RequestCaptured):
        if form == "named":
            kwargs = dict(state)
            if method == "update":
                kwargs["activity_id"] = "activity-1"
            getattr(client.live_activities, method)(*args, **kwargs)
        else:
            request = {"content_state": state}
            if method == "update":
                request["activity_id"] = "activity-1"
            getattr(client.live_activities, method)(*args, request)
    sent = requests[-1]["content_state"]
    assert datetime.fromisoformat(sent["timer_start_at"].replace("Z", "+00:00")) == datetime(2026, 11, 19, 1, 0, tzinfo=timezone.utc)
    assert datetime.fromisoformat(sent["timer_end_at"].replace("Z", "+00:00")) == datetime(2026, 11, 19, 2, 0, tzinfo=timezone.utc)
