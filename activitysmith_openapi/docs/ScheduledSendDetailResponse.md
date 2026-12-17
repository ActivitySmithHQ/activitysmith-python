# ScheduledSendDetailResponse


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**schedule_id** | **str** | ID of the scheduled send. Use it to read or cancel it. | 
**kind** | **str** | What it sends: a Push Notification, a Live Activity stream update (&#x60;PUT /live-activity/stream/{stream_key}&#x60;), or a stream end (&#x60;DELETE /live-activity/stream/{stream_key}&#x60;). | 
**status** | **str** | &#x60;scheduled&#x60; is waiting, &#x60;sending&#x60; is running now, &#x60;sent&#x60; went through, &#x60;failed&#x60; did not go through, and &#x60;cancelled&#x60; was stopped before it ran. | 
**status_reason** | **str** | Why it failed or was cancelled, such as &#x60;cancelled_by_request&#x60;, &#x60;api_key_deleted&#x60;, or the &#x60;code&#x60; the send returned. Null otherwise. | 
**send_at** | **datetime** | When it is sent. Sends go out within a few seconds of this time. | 
**stream_key** | **str** | The Live Activity stream key, or null for Push Notifications. | 
**request** | **object** | The request body it sends, without &#x60;send_at&#x60; and &#x60;send_in_seconds&#x60;. | 
**result** | **object** | Null until it runs. Then &#x60;http_status&#x60; and the main fields of the send response, such as &#x60;notification_id&#x60;, &#x60;activity_id&#x60;, &#x60;devices_notified&#x60;, &#x60;code&#x60;, and &#x60;message&#x60;. | 
**created_at** | **datetime** |  | 
**finished_at** | **datetime** | When it was sent, failed, or was cancelled. | 
**server_time** | **datetime** | The current time on the server. | 

## Example

```python
from activitysmith_openapi.models.scheduled_send_detail_response import ScheduledSendDetailResponse

# TODO update the JSON string below
json = "{}"
# create an instance of ScheduledSendDetailResponse from a JSON string
scheduled_send_detail_response_instance = ScheduledSendDetailResponse.from_json(json)
# print the JSON string representation of the object
print(ScheduledSendDetailResponse.to_json())

# convert the object into a dict
scheduled_send_detail_response_dict = scheduled_send_detail_response_instance.to_dict()
# create an instance of ScheduledSendDetailResponse from a dict
scheduled_send_detail_response_from_dict = ScheduledSendDetailResponse.from_dict(scheduled_send_detail_response_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


