# LiveActivityStreamDeleteRequest

Optional payload for ending a managed stream. When omitted, ActivitySmith ends the stream using the latest known state when possible.

## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**metadata** | [**Dict[str, MetadataValue]**](MetadataValue.md) | Additional information shown in notification and Live Activity details in ActivitySmith. Not displayed in the Push Notification or Live Activity on the device. Values must be strings, finite numbers, or booleans. At most 50 entries and 16 KB of serialized UTF-8 JSON. Omit on updates to preserve existing Metadata; send {} to clear it. | [optional] 
**tags** | **List[str]** | Optional tags to organize and filter notification history. | [optional] 
**content_state** | [**StreamContentState**](StreamContentState.md) |  | [optional] 
**action** | [**LiveActivityAction**](LiveActivityAction.md) |  | [optional] 
**secondary_action** | [**LiveActivityAction**](LiveActivityAction.md) | Optional secondary action button. Supported for alert, progress, segmented_progress, and value Live Activities. Uses the same open_url and webhook shapes as action, including app URL schemes and dismiss_after_action. | [optional] 
**alert** | [**AlertPayload**](AlertPayload.md) |  | [optional] 
**sound** | **str** | Optional sound for the end. Ends are silent unless you set one. iOS plays the sound only while the screen is on. Sounds bundled with the ActivitySmith app: &#x60;arrive&#x60;, &#x60;bell&#x60;, &#x60;bells&#x60;, &#x60;bitflip&#x60;, &#x60;bloom&#x60;, &#x60;callout&#x60;, &#x60;chime&#x60;, &#x60;coin&#x60;, &#x60;corrupt&#x60;, &#x60;crest&#x60;, &#x60;cue&#x60;, &#x60;ding&#x60;, &#x60;drop&#x60;, &#x60;ember&#x60;, &#x60;emblem&#x60;, &#x60;flourish&#x60;, &#x60;glimmer&#x60;, &#x60;glint&#x60;, &#x60;glitch&#x60;, &#x60;lantern&#x60;, &#x60;nightfall&#x60;, &#x60;nudge&#x60;, &#x60;pixel&#x60;, &#x60;pop&#x60;, &#x60;signal&#x60;, &#x60;streak&#x60;, &#x60;tally&#x60;, &#x60;wand&#x60;, &#x60;whoosh&#x60;, &#x60;zip&#x60;. Use &#x60;default&#x60; for the sound picked on the device, or &#x60;none&#x60; for no sound. | [optional] 
**send_at** | **datetime** | End the stream later, at this time: ISO 8601 with a time zone, such as &#x60;2027-01-05T09:00:00Z&#x60;, up to 30 days ahead. The response is then &#x60;202&#x60; with a &#x60;schedule_id&#x60;, and nothing happens until that time. Send &#x60;send_at&#x60; or &#x60;send_in_seconds&#x60;, not both. | [optional] 
**send_in_seconds** | **int** | End the stream later, after this many seconds, up to 30 days. Use it when you do not know the current time. The response is then &#x60;202&#x60; with a &#x60;schedule_id&#x60;, and nothing happens until that time. | [optional] 

## Example

```python
from activitysmith_openapi.models.live_activity_stream_delete_request import LiveActivityStreamDeleteRequest

# TODO update the JSON string below
json = "{}"
# create an instance of LiveActivityStreamDeleteRequest from a JSON string
live_activity_stream_delete_request_instance = LiveActivityStreamDeleteRequest.from_json(json)
# print the JSON string representation of the object
print(LiveActivityStreamDeleteRequest.to_json())

# convert the object into a dict
live_activity_stream_delete_request_dict = live_activity_stream_delete_request_instance.to_dict()
# create an instance of LiveActivityStreamDeleteRequest from a dict
live_activity_stream_delete_request_from_dict = LiveActivityStreamDeleteRequest.from_dict(live_activity_stream_delete_request_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


