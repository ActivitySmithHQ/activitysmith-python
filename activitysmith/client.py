from __future__ import annotations

from .normalization import normalize_metadata_request

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from activitysmith_openapi.configuration import Configuration
from activitysmith_openapi.api_client import ApiClient

from activitysmith_openapi.api.live_activities_api import LiveActivitiesApi
from activitysmith_openapi.api.metrics_api import MetricsApi
from activitysmith_openapi.api.push_notifications_api import PushNotificationsApi
from activitysmith_openapi.api.app_icon_badges_api import AppIconBadgesApi
from activitysmith_openapi.api.devices_api import DevicesApi
from activitysmith_openapi.api.scheduling_api import SchedulingApi

from activitysmith_openapi.models.metric_value_update_request import MetricValueUpdateRequest

from .normalization import normalize_live_activity_request, normalize_metric_request

SDK_VERSION = "1.20.0"
SDK_HEADER_NAME = "X-ActivitySmith-SDK"
SDK_HEADER_VALUE = f"python-v{SDK_VERSION}"


def _request_value(request: Any, key: str) -> Any:
    if isinstance(request, dict):
        return request.get(key)

    return getattr(request, key, None)


def _has_media(request: Any) -> bool:
    media = _request_value(request, "media")
    if isinstance(media, str):
        return media.strip() != ""
    return media is not None


def _has_actions(request: Any) -> bool:
    actions = _request_value(request, "actions")
    if actions is None:
        return False
    if isinstance(actions, (list, tuple, set, dict)):
        return len(actions) > 0
    return True


_PUSH_INTERRUPTION_LEVELS = ("passive", "active", "time-sensitive")


def _validate_push_request(request: Any) -> Any:
    if _has_media(request) and _has_actions(request):
        raise ValueError("ActivitySmith: media cannot be combined with actions")
    level = _request_value(request, "interruption_level")
    if hasattr(level, "value"):
        level = level.value
    if level is not None and level not in _PUSH_INTERRUPTION_LEVELS:
        raise ValueError("ActivitySmith: interruption_level must be passive, active, or time-sensitive")
    return request


def _metric_value_request(value_or_request: Any, timestamp: Any | None = None) -> Any:
    if isinstance(value_or_request, MetricValueUpdateRequest):
        if timestamp is None:
            return value_or_request
        return value_or_request.model_copy(update={"timestamp": timestamp})

    if isinstance(value_or_request, dict) and "value" in value_or_request:
        if timestamp is None:
            return value_or_request

        request = dict(value_or_request)
        request["timestamp"] = timestamp
        return request

    request = {"value": value_or_request}
    if timestamp is not None:
        request["timestamp"] = timestamp

    return request


def _normalize_channels_target(request: Any) -> Any:
    if not isinstance(request, dict):
        return request

    if "target" in request or "channels" not in request:
        return request

    normalized = dict(request)
    raw_channels = normalized.pop("channels")

    channels: list[str] = []
    if isinstance(raw_channels, str):
        channels = [item.strip() for item in raw_channels.split(",") if item.strip() != ""]
    elif isinstance(raw_channels, (list, tuple)):
        channels = [item.strip() for item in raw_channels if isinstance(item, str) and item.strip() != ""]

    if channels:
        normalized["target"] = {"channels": channels}

    return normalized


def _target_value(target: Any, key: str) -> Any:
    if isinstance(target, dict):
        return target.get(key)
    return getattr(target, key, None)


def _normalize_users_target(request: Any) -> Any:
    """Turn a top-level users shortcut into target.users (Push Notifications only)."""
    if isinstance(request, dict) and "users" in request:
        normalized = dict(request)
        raw_users = normalized.pop("users")

        users: list[str] = []
        if isinstance(raw_users, str):
            users = [item.strip() for item in raw_users.split(",") if item.strip() != ""]
        elif isinstance(raw_users, (list, tuple)):
            users = [item.strip() for item in raw_users if isinstance(item, str) and item.strip() != ""]

        if not users:
            raise ValueError("ActivitySmith: users must contain at least one email")
        if "channels" in normalized:
            raise ValueError("ActivitySmith: send either channels or users, not both")
        if normalized.get("target") is not None:
            raise ValueError("ActivitySmith: pass users either as users or inside target, not both")

        normalized["target"] = {"users": users}
        request = normalized

    target = _request_value(request, "target")
    if target is not None:
        target_users = _target_value(target, "users")
        if target_users is not None:
            if isinstance(target_users, (list, tuple)) and len(target_users) == 0:
                # Never drop an empty list: a send without users reaches the whole account.
                raise ValueError("ActivitySmith: users must contain at least one email")
            if _target_value(target, "channels") is not None:
                raise ValueError("ActivitySmith: send either channels or users, not both")

    return request


def _compact_dict(values: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value is not None}


def _schedule_send_at(send_at: Any) -> Any:
    if not isinstance(send_at, datetime):
        return send_at
    if send_at.tzinfo is None or send_at.utcoffset() is None:
        raise ValueError(
            "ActivitySmith: send_at needs a time zone, such as datetime(2027, 1, 5, 9, 0, tzinfo=timezone.utc)"
        )
    return send_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _with_schedule_timing(request: Any, send_at: Any | None = None, send_in_seconds: Any | None = None) -> Any:
    timing = _compact_dict({"send_at": send_at, "send_in_seconds": send_in_seconds})
    if timing:
        if request is None:
            request = {}
        elif not isinstance(request, dict):
            raise TypeError(
                "ActivitySmith: send_at and send_in_seconds can only be combined with a dict request"
            )
        request = {**request, **timing}

    if _request_value(request, "send_at") is not None and _request_value(request, "send_in_seconds") is not None:
        raise ValueError("ActivitySmith: send either send_at or send_in_seconds, not both")

    if isinstance(request, dict) and request.get("send_at") is not None:
        request = {**request, "send_at": _schedule_send_at(request["send_at"])}
    else:
        _schedule_send_at(_request_value(request, "send_at"))

    return request


def metric(
    label: str,
    value: Any,
    *,
    unit: str | None = None,
    color: str | None = None,
) -> dict[str, Any]:
    return _compact_dict(
        {
            "label": label,
            "value": value,
            "unit": unit,
            "color": color,
        }
    )


def action(
    title: str,
    type: str,
    url: str,
    *,
    method: str | None = None,
    body: Any | None = None,
    dismiss_after_action: bool | None = None,
) -> dict[str, Any]:
    return _compact_dict(
        {
            "title": title,
            "type": type,
            "url": url,
            "method": method,
            "body": body,
            "dismiss_after_action": dismiss_after_action,
        }
    )


def alert_icon(
    symbol: str,
    *,
    color: str | None = None,
) -> dict[str, Any]:
    return _compact_dict(
        {
            "symbol": symbol,
            "color": color,
        }
    )


def alert_badge(
    title: str,
    *,
    color: str | None = None,
) -> dict[str, Any]:
    return _compact_dict(
        {
            "title": title,
            "color": color,
        }
    )


def _normalize_live_activity_content_state(content_state: Any) -> Any:
    return content_state


def content_state(
    title: str,
    *,
    type: str | None = None,
    subtitle: str | None = None,
    message: str | None = None,
    icon: Any | None = None,
    badge: Any | None = None,
    metrics: Any | None = None,
    number_of_steps: int | None = None,
    current_step: int | None = None,
    percentage: int | float | None = None,
    value: str | int | float | None = None,
    upper_limit: int | float | None = None,
    duration_seconds: int | float | None = None,
    counts_down: bool | None = None,
    timer_start_at: str | datetime | None = None,
    timer_end_at: str | datetime | None = None,
    color: str | None = None,
    step_color: str | None = None,
    auto_dismiss_seconds: int | None = None,
    auto_dismiss_minutes: int | None = None,
) -> dict[str, Any]:
    state = _compact_dict(
        {
            "title": title,
            "subtitle": subtitle,
            "type": type,
            "message": message,
            "icon": icon,
            "badge": badge,
            "metrics": metrics,
            "number_of_steps": number_of_steps,
            "current_step": current_step,
            "percentage": percentage,
            "value": value,
            "upper_limit": upper_limit,
            "duration_seconds": duration_seconds,
            "counts_down": counts_down,
            "timer_start_at": timer_start_at,
            "timer_end_at": timer_end_at,
            "color": color,
            "step_color": step_color,
            "auto_dismiss_seconds": auto_dismiss_seconds,
            "auto_dismiss_minutes": auto_dismiss_minutes,
        }
    )
    return _normalize_live_activity_content_state(state)


def _build_push_request(
    request: Any | None,
    *,
    title: Any | None = None,
    message: Any | None = None,
    subtitle: Any | None = None,
    media: Any | None = None,
    redirection: Any | None = None,
    actions: Any | None = None,
    target: Any | None = None,
    channels: Any | None = None,
    users: Any | None = None,
    tags: Any | None = None,
    metadata: Any | None = None,
    icon: Any | None = None,
    interruption_level: Any | None = None,
    sound: Any | None = None,
) -> Any:
    request_fields = _compact_dict(
        {
            "title": title,
            "message": message,
            "subtitle": subtitle,
            "media": media,
            "redirection": redirection,
            "actions": actions,
            "target": target,
            "channels": channels,
            "users": users,
            "tags": tags,
            "metadata": metadata,
            "icon": icon,
            "interruption_level": interruption_level,
            "sound": sound,
        }
    )

    if not request_fields:
        return request

    if request is None:
        normalized: dict[str, Any] = {}
    elif isinstance(request, dict):
        normalized = dict(request)
    else:
        raise TypeError(
            "ActivitySmith: named push notification fields can only be combined with a dict request"
        )

    normalized.update(request_fields)
    return normalized


class PushInterruptionLevel:
    """Push Notification interruption levels."""

    PASSIVE = "passive"
    ACTIVE = "active"
    TIME_SENSITIVE = "time-sensitive"


class LiveActivityColor:
    LIME = "lime"
    GREEN = "green"
    CYAN = "cyan"
    BLUE = "blue"
    PURPLE = "purple"
    MAGENTA = "magenta"
    RED = "red"
    ORANGE = "orange"
    YELLOW = "yellow"
    GRAY = "gray"


def _build_live_activity_request(
    request: Any | None,
    *,
    activity_id: Any | None = None,
    content_state: Any | None = None,
    title: Any | None = None,
    subtitle: Any | None = None,
    type: Any | None = None,
    message: Any | None = None,
    icon: Any | None = None,
    badge: Any | None = None,
    metrics: Any | None = None,
    number_of_steps: Any | None = None,
    current_step: Any | None = None,
    percentage: Any | None = None,
    value: Any | None = None,
    upper_limit: Any | None = None,
    duration_seconds: Any | None = None,
    counts_down: Any | None = None,
    timer_start_at: Any | None = None,
    timer_end_at: Any | None = None,
    color: Any | None = None,
    step_color: Any | None = None,
    auto_dismiss_seconds: Any | None = None,
    auto_dismiss_minutes: Any | None = None,
    action: Any | None = None,
    secondary_action: Any | None = None,
    alert: Any | None = None,
    target: Any | None = None,
    channels: Any | None = None,
    tags: Any | None = None,
    metadata: Any | None = None,
    sound: Any | None = None,
    relevance_score: Any | None = None,
) -> Any:
    content_state_fields = _compact_dict(
        {
            "title": title,
            "subtitle": subtitle,
            "type": type,
            "message": message,
            "icon": icon,
            "badge": badge,
            "metrics": metrics,
            "number_of_steps": number_of_steps,
            "current_step": current_step,
            "percentage": percentage,
            "value": value,
            "upper_limit": upper_limit,
            "duration_seconds": duration_seconds,
            "counts_down": counts_down,
            "timer_start_at": timer_start_at,
            "timer_end_at": timer_end_at,
            "color": color,
            "step_color": step_color,
            "auto_dismiss_seconds": auto_dismiss_seconds,
            "auto_dismiss_minutes": auto_dismiss_minutes,
        }
    )
    content_state_fields = _normalize_live_activity_content_state(content_state_fields)
    request_fields = _compact_dict(
        {
            "activity_id": activity_id,
            "action": action,
            "secondary_action": secondary_action,
            "alert": alert,
            "target": target,
            "channels": channels,
            "tags": tags,
            "metadata": metadata,
            "sound": sound,
            "relevance_score": relevance_score,
        }
    )

    if content_state is None and not content_state_fields and not request_fields:
        return normalize_live_activity_request(request)

    if request is None:
        normalized: dict[str, Any] = {}
    elif isinstance(request, dict):
        normalized = dict(request)
    else:
        raise TypeError(
            "ActivitySmith: named Live Activity fields can only be combined with a dict request"
        )

    if content_state is not None:
        content_state = _normalize_live_activity_content_state(content_state)
        existing_content_state = normalized.get("content_state")
        if existing_content_state is None:
            normalized["content_state"] = content_state
        elif isinstance(existing_content_state, dict) and isinstance(content_state, dict):
            normalized["content_state"] = {**existing_content_state, **content_state}
        else:
            raise TypeError("ActivitySmith: content_state must be a dict")

    if content_state_fields:
        existing_content_state = normalized.get("content_state")
        if existing_content_state is None:
            normalized["content_state"] = content_state_fields
        elif isinstance(existing_content_state, dict):
            normalized["content_state"] = {**existing_content_state, **content_state_fields}
        else:
            raise TypeError("ActivitySmith: content_state must be a dict")
        normalized["content_state"] = _normalize_live_activity_content_state(
            normalized["content_state"]
        )

    normalized.update(request_fields)
    return normalize_live_activity_request(normalized)


class NotificationsResource:
    def __init__(self, api: PushNotificationsApi) -> None:
        self._api = api

    def send(
        self,
        request: Any | None = None,
        *,
        title: Any | None = None,
        message: Any | None = None,
        subtitle: Any | None = None,
        media: Any | None = None,
        redirection: Any | None = None,
        actions: Any | None = None,
        target: Any | None = None,
        channels: Any | None = None,
        users: Any | None = None,
        tags: Any | None = None,
        metadata: Any | None = None,
        icon: Any | None = None,
        interruption_level: Any | None = None,
        sound: Any | None = None,
        send_at: str | datetime | None = None,
        send_in_seconds: int | None = None,
    ):
        """Send a Push Notification.

        To send it only to some team members, pass users with their emails. Only their
        devices get it. Send either channels or users, not both. An empty users list
        raises ValueError instead of sending to everyone.

        To send it later, pass send_at (an ISO 8601 string with a time zone, or a datetime
        with a time zone) or send_in_seconds, not both. Nothing is sent yet. The result is
        then the scheduled send, with its schedule_id.
        """
        request = _build_push_request(
            request,
            title=title,
            message=message,
            subtitle=subtitle,
            media=media,
            redirection=redirection,
            actions=actions,
            target=target,
            channels=channels,
            users=users,
            tags=tags,
            metadata=metadata,
            icon=icon,
            interruption_level=interruption_level,
            sound=sound,
        )
        request = _with_schedule_timing(request, send_at, send_in_seconds)
        normalized = normalize_metadata_request(
            _validate_push_request(_normalize_channels_target(_normalize_users_target(request)))
        )
        # A scheduled send returns 202, which the generated client reads as ScheduledSendAcceptedResponse.
        return self._api.send_push_notification(
            push_notification_request=normalized
        )

    # Backward-compatible alias.
    def send_push_notification(self, push_notification_request: Any | None = None, **fields: Any):
        return self.send(push_notification_request, **fields)

    def replace(
        self,
        notification_id: str,
        request: Any | None = None,
        *,
        title: Any | None = None,
        message: Any | None = None,
        subtitle: Any | None = None,
        media: Any | None = None,
        redirection: Any | None = None,
        actions: Any | None = None,
        tags: Any | None = None,
        metadata: Any | None = None,
        icon: Any | None = None,
    ):
        """Silently replace a sent Push Notification, using the notification_id returned by send()."""
        request = _build_push_request(
            request,
            title=title,
            message=message,
            subtitle=subtitle,
            media=media,
            redirection=redirection,
            actions=actions,
            tags=tags,
            metadata=metadata,
            icon=icon,
        )
        normalized = normalize_metadata_request(_validate_push_request(request))
        return self._api.replace_push_notification(
            notification_id=notification_id,
            push_notification_replace_request=normalized,
        )

    # Generated-style alias.
    def replace_push_notification(
        self,
        notification_id: str,
        push_notification_replace_request: Any | None = None,
        **fields: Any,
    ):
        return self.replace(notification_id, push_notification_replace_request, **fields)

    def dismiss(self, notification_id: str):
        """Clear a sent Push Notification from the Lock Screen and Notification Center.

        Pass the notification_id returned by send(). History keeps the notification.
        """
        return self._api.dismiss_push_notification(notification_id=notification_id)

    # Generated-style alias.
    def dismiss_push_notification(self, notification_id: str):
        return self.dismiss(notification_id)


class LiveActivitiesResource:
    TYPE_SEGMENTED_PROGRESS = "segmented_progress"
    TYPE_PROGRESS = "progress"
    TYPE_METRICS = "metrics"
    TYPE_STATS = "stats"
    TYPE_ALERT = "alert"
    TYPE_TIMER = "timer"
    TYPE_VALUE = "value"

    def __init__(self, api: LiveActivitiesApi) -> None:
        self._api = api

    @staticmethod
    def metric(
        label: str,
        value: Any,
        *,
        unit: str | None = None,
        color: str | None = None,
    ) -> dict[str, Any]:
        return metric(label, value, unit=unit, color=color)

    @staticmethod
    def alert_icon(
        symbol: str,
        *,
        color: str | None = None,
    ) -> dict[str, Any]:
        return alert_icon(symbol, color=color)

    @staticmethod
    def alert_badge(
        title: str,
        *,
        color: str | None = None,
    ) -> dict[str, Any]:
        return alert_badge(title, color=color)

    def start(
        self,
        request: Any | None = None,
        *,
        content_state: Any | None = None,
        title: Any | None = None,
        subtitle: Any | None = None,
        type: Any | None = None,
        message: Any | None = None,
        icon: Any | None = None,
        badge: Any | None = None,
        metrics: Any | None = None,
        number_of_steps: Any | None = None,
        current_step: Any | None = None,
        percentage: Any | None = None,
        value: Any | None = None,
        upper_limit: Any | None = None,
        duration_seconds: Any | None = None,
        counts_down: Any | None = None,
        timer_start_at: Any | None = None,
        timer_end_at: Any | None = None,
        color: Any | None = None,
        step_color: Any | None = None,
        action: Any | None = None,
        secondary_action: Any | None = None,
        alert: Any | None = None,
        target: Any | None = None,
        channels: Any | None = None,
        tags: Any | None = None,
        metadata: Any | None = None,
        sound: Any | None = None,
        relevance_score: Any | None = None,
    ):
        request = _build_live_activity_request(
            request,
            content_state=content_state,
            title=title,
            subtitle=subtitle,
            type=type,
            message=message,
            icon=icon,
            badge=badge,
            metrics=metrics,
            number_of_steps=number_of_steps,
            current_step=current_step,
            percentage=percentage,
            value=value,
            upper_limit=upper_limit,
            duration_seconds=duration_seconds,
            counts_down=counts_down,
            timer_start_at=timer_start_at,
            timer_end_at=timer_end_at,
            color=color,
            step_color=step_color,
            action=action,
            secondary_action=secondary_action,
            alert=alert,
            target=target,
            channels=channels,
            tags=tags,
            metadata=metadata,
            sound=sound,
            relevance_score=relevance_score,
        )
        return self._api.start_live_activity(
            live_activity_start_request=_normalize_channels_target(request)
        )

    def update(
        self,
        request: Any | None = None,
        *,
        activity_id: Any | None = None,
        content_state: Any | None = None,
        title: Any | None = None,
        subtitle: Any | None = None,
        type: Any | None = None,
        message: Any | None = None,
        icon: Any | None = None,
        badge: Any | None = None,
        metrics: Any | None = None,
        number_of_steps: Any | None = None,
        current_step: Any | None = None,
        percentage: Any | None = None,
        value: Any | None = None,
        upper_limit: Any | None = None,
        duration_seconds: Any | None = None,
        counts_down: Any | None = None,
        timer_start_at: Any | None = None,
        timer_end_at: Any | None = None,
        color: Any | None = None,
        step_color: Any | None = None,
        action: Any | None = None,
        secondary_action: Any | None = None,
        tags: Any | None = None,
        metadata: Any | None = None,
        sound: Any | None = None,
        relevance_score: Any | None = None,
    ):
        request = _build_live_activity_request(
            request,
            activity_id=activity_id,
            content_state=content_state,
            title=title,
            subtitle=subtitle,
            type=type,
            message=message,
            icon=icon,
            badge=badge,
            metrics=metrics,
            number_of_steps=number_of_steps,
            current_step=current_step,
            percentage=percentage,
            value=value,
            upper_limit=upper_limit,
            duration_seconds=duration_seconds,
            counts_down=counts_down,
            timer_start_at=timer_start_at,
            timer_end_at=timer_end_at,
            color=color,
            step_color=step_color,
            action=action,
            secondary_action=secondary_action,
            tags=tags,
            metadata=metadata,
            sound=sound,
            relevance_score=relevance_score,
        )
        return self._api.update_live_activity(live_activity_update_request=request)

    def end(
        self,
        request: Any | None = None,
        *,
        activity_id: Any | None = None,
        content_state: Any | None = None,
        title: Any | None = None,
        subtitle: Any | None = None,
        type: Any | None = None,
        message: Any | None = None,
        icon: Any | None = None,
        badge: Any | None = None,
        metrics: Any | None = None,
        number_of_steps: Any | None = None,
        current_step: Any | None = None,
        percentage: Any | None = None,
        value: Any | None = None,
        upper_limit: Any | None = None,
        duration_seconds: Any | None = None,
        counts_down: Any | None = None,
        color: Any | None = None,
        step_color: Any | None = None,
        auto_dismiss_minutes: Any | None = None,
        action: Any | None = None,
        secondary_action: Any | None = None,
        tags: Any | None = None,
        metadata: Any | None = None,
        sound: Any | None = None,
    ):
        request = _build_live_activity_request(
            request,
            activity_id=activity_id,
            content_state=content_state,
            title=title,
            subtitle=subtitle,
            type=type,
            message=message,
            icon=icon,
            badge=badge,
            metrics=metrics,
            number_of_steps=number_of_steps,
            current_step=current_step,
            percentage=percentage,
            value=value,
            upper_limit=upper_limit,
            duration_seconds=duration_seconds,
            counts_down=counts_down,
            color=color,
            step_color=step_color,
            auto_dismiss_minutes=auto_dismiss_minutes,
            action=action,
            secondary_action=secondary_action,
            tags=tags,
            metadata=metadata,
            sound=sound,
        )
        return self._api.end_live_activity(live_activity_end_request=request)

    def stream(
        self,
        stream_key: str,
        request: Any | None = None,
        *,
        content_state: Any | None = None,
        title: Any | None = None,
        subtitle: Any | None = None,
        type: Any | None = None,
        message: Any | None = None,
        icon: Any | None = None,
        badge: Any | None = None,
        metrics: Any | None = None,
        number_of_steps: Any | None = None,
        current_step: Any | None = None,
        percentage: Any | None = None,
        value: Any | None = None,
        upper_limit: Any | None = None,
        duration_seconds: Any | None = None,
        counts_down: Any | None = None,
        timer_start_at: Any | None = None,
        timer_end_at: Any | None = None,
        color: Any | None = None,
        step_color: Any | None = None,
        action: Any | None = None,
        secondary_action: Any | None = None,
        alert: Any | None = None,
        target: Any | None = None,
        channels: Any | None = None,
        tags: Any | None = None,
        metadata: Any | None = None,
        sound: Any | None = None,
        relevance_score: Any | None = None,
        send_at: str | datetime | None = None,
        send_in_seconds: int | None = None,
    ):
        """Start or update the Live Activity for this stream key.

        To apply the update later, pass send_at (an ISO 8601 string with a time zone, or a
        datetime with a time zone) or send_in_seconds, not both. The result is then the
        scheduled send, with its schedule_id.
        """
        request = _build_live_activity_request(
            request,
            content_state=content_state,
            title=title,
            subtitle=subtitle,
            type=type,
            message=message,
            icon=icon,
            badge=badge,
            metrics=metrics,
            number_of_steps=number_of_steps,
            current_step=current_step,
            percentage=percentage,
            value=value,
            upper_limit=upper_limit,
            duration_seconds=duration_seconds,
            counts_down=counts_down,
            timer_start_at=timer_start_at,
            timer_end_at=timer_end_at,
            color=color,
            step_color=step_color,
            action=action,
            secondary_action=secondary_action,
            alert=alert,
            target=target,
            channels=channels,
            tags=tags,
            metadata=metadata,
            sound=sound,
            relevance_score=relevance_score,
        )
        request = _with_schedule_timing(request, send_at, send_in_seconds)
        return self._api.reconcile_live_activity_stream(
            stream_key=stream_key,
            live_activity_stream_request=_normalize_channels_target(request),
        )

    def end_stream(
        self,
        stream_key: str,
        request: Any | None = None,
        *,
        content_state: Any | None = None,
        title: Any | None = None,
        subtitle: Any | None = None,
        type: Any | None = None,
        message: Any | None = None,
        icon: Any | None = None,
        badge: Any | None = None,
        metrics: Any | None = None,
        number_of_steps: Any | None = None,
        current_step: Any | None = None,
        percentage: Any | None = None,
        value: Any | None = None,
        upper_limit: Any | None = None,
        duration_seconds: Any | None = None,
        counts_down: Any | None = None,
        timer_start_at: Any | None = None,
        timer_end_at: Any | None = None,
        color: Any | None = None,
        step_color: Any | None = None,
        auto_dismiss_minutes: Any | None = None,
        action: Any | None = None,
        secondary_action: Any | None = None,
        alert: Any | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        sound: str | None = None,
        send_at: str | datetime | None = None,
        send_in_seconds: int | None = None,
    ):
        """End the Live Activity for this stream key.

        To end it later, pass send_at (an ISO 8601 string with a time zone, or a datetime
        with a time zone) or send_in_seconds, not both. The result is then the scheduled
        send, with its schedule_id.
        """
        request = _build_live_activity_request(
            request,
            content_state=content_state,
            title=title,
            subtitle=subtitle,
            type=type,
            message=message,
            icon=icon,
            badge=badge,
            metrics=metrics,
            number_of_steps=number_of_steps,
            current_step=current_step,
            percentage=percentage,
            value=value,
            upper_limit=upper_limit,
            duration_seconds=duration_seconds,
            counts_down=counts_down,
            timer_start_at=timer_start_at,
            timer_end_at=timer_end_at,
            color=color,
            step_color=step_color,
            auto_dismiss_minutes=auto_dismiss_minutes,
            action=action,
            secondary_action=secondary_action,
            alert=alert,
            tags=tags,
            metadata=metadata,
            sound=sound,
        )
        request = _with_schedule_timing(request, send_at, send_in_seconds)
        return self._api.end_live_activity_stream(
            stream_key=stream_key,
            live_activity_stream_delete_request=request,
        )

    # Backward-compatible aliases.
    def start_live_activity(self, live_activity_start_request: Any | None = None, **kwargs: Any):
        return self.start(live_activity_start_request, **kwargs)

    def update_live_activity(self, live_activity_update_request: Any | None = None, **kwargs: Any):
        return self.update(live_activity_update_request, **kwargs)

    def end_live_activity(self, live_activity_end_request: Any | None = None, **kwargs: Any):
        return self.end(live_activity_end_request, **kwargs)

    def reconcile_live_activity_stream(
        self,
        stream_key: str,
        live_activity_stream_request: Any | None = None,
        **kwargs: Any,
    ):
        return self.stream(stream_key, live_activity_stream_request, **kwargs)

    def end_live_activity_stream(
        self,
        stream_key: str,
        live_activity_stream_delete_request: Any | None = None,
        **kwargs: Any,
    ):
        return self.end_stream(stream_key, live_activity_stream_delete_request, **kwargs)


class MetricsResource:
    def __init__(self, api: MetricsApi) -> None:
        self._api = api

    def update(self, key: str, value_or_request: Any, timestamp: Any | None = None):
        return self._api.update_metric_value(
            key=key,
            metric_value_update_request=normalize_metric_request(
                _metric_value_request(value_or_request, timestamp)
            ),
        )

    def create(self, key: str, definition: Any | None = None, **fields: Any):
        """Create the metric, or update the fields sent for an existing one.

        Omitted fields keep their current values, so it is safe to call on every start.
        """
        request = dict(definition or {})
        request.update({name: value for name, value in fields.items() if value is not None})
        return self._api.upsert_metric(key=key, metric_upsert_request=request or None)

    # Backward-compatible generated-style aliases.
    def upsert_metric(self, key: str, metric_upsert_request: Any | None = None):
        return self._api.upsert_metric(key=key, metric_upsert_request=metric_upsert_request)

    def update_metric_value(self, key: str, metric_value_update_request: Any):
        return self._api.update_metric_value(
            key=key,
            metric_value_update_request=normalize_metric_request(metric_value_update_request),
        )


class DevicesResource:
    def __init__(self, api: DevicesApi) -> None:
        self._api = api

    def list(
        self,
        limit: int | None = None,
        offset: int | None = None,
        include_inactive: bool | None = None,
    ):
        """List the iPhones and iPads paired to the account, active devices first."""
        return self._api.list_account_devices(
            limit=limit,
            offset=offset,
            include_inactive=include_inactive,
        )

    # Generated-style alias.
    def list_account_devices(
        self,
        limit: int | None = None,
        offset: int | None = None,
        include_inactive: bool | None = None,
    ):
        return self.list(limit=limit, offset=offset, include_inactive=include_inactive)


class ScheduledResource:
    def __init__(self, api: SchedulingApi) -> None:
        self._api = api

    def list(
        self,
        *,
        status: str | None = None,
        kind: str | None = None,
        stream_key: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ):
        """List the Push Notifications and Live Activity updates you scheduled.

        Pass status="scheduled" to see what is still waiting. kind is push_notification,
        live_activity_stream_set, or live_activity_stream_end. For the next page, pass
        meta.next_offset as offset.
        """
        return self._api.list_scheduled_sends(
            status=status,
            kind=kind,
            stream_key=stream_key,
            limit=limit,
            offset=offset,
        )

    def get(self, schedule_id: str):
        """Get one scheduled send with its status and, after it goes out, its result."""
        return self._api.get_scheduled_send(schedule_id=schedule_id)

    def cancel(self, schedule_id: str):
        """Cancel a scheduled send before it goes out."""
        return self._api.cancel_scheduled_send(schedule_id=schedule_id)

    # Generated-style aliases.
    def list_scheduled_sends(
        self,
        status: str | None = None,
        kind: str | None = None,
        stream_key: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ):
        return self.list(status=status, kind=kind, stream_key=stream_key, limit=limit, offset=offset)

    def get_scheduled_send(self, schedule_id: str):
        return self.get(schedule_id)

    def cancel_scheduled_send(self, schedule_id: str):
        return self.cancel(schedule_id)


@dataclass
class ActivitySmith:
    api_key: str

    def __post_init__(self) -> None:
        if not self.api_key:
            raise ValueError("ActivitySmith: api_key is required")

        config = Configuration(access_token=self.api_key)

        api_client = ApiClient(configuration=config)
        api_client.user_agent = f"activitysmith-python/{SDK_VERSION}"
        api_client.set_default_header(SDK_HEADER_NAME, SDK_HEADER_VALUE)

        self.notifications = NotificationsResource(PushNotificationsApi(api_client))
        self.live_activities = LiveActivitiesResource(LiveActivitiesApi(api_client))
        self.metrics = MetricsResource(MetricsApi(api_client))
        self.devices = DevicesResource(DevicesApi(api_client))
        self.scheduled = ScheduledResource(SchedulingApi(api_client))
        self._app_icon_badges = AppIconBadgesApi(api_client)

    def badge_count(self, value: int, *, channels: Any | None = None):
        request = _compact_dict({"badge": value, "channels": channels})
        return self._app_icon_badges.update_app_icon_badge_count(
            app_icon_badge_count_update_request=_normalize_channels_target(request)
        )
