# LiveActivityStreamPutResponse

Returned after a managed stream request is reconciled.

## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**success** | **bool** |  | 
**operation** | **str** | &#x60;paused&#x60; means the stream is paused: the update shows nothing, and resuming the stream shows the newest one. | 
**stream_key** | **str** |  | 
**activity_id** | **str** |  | [optional] 
**previous_activity_id** | **str** |  | [optional] 
**devices_notified** | **int** |  | [optional] 
**devices_queued** | **int** |  | [optional] 
**users_notified** | **int** |  | [optional] 
**effective_channel_slugs** | **List[str]** |  | [optional] 
**tags** | **List[str]** | Optional tags to organize and filter notification history. | [optional] 
**warning** | **str** | Present on &#x60;updated&#x60; responses when the current Live Activity has received more than 12 updates and has averaged more than one update every 2 minutes since it started. The update is still sent, but iOS may throttle Live Activities that update this often. | [optional] 
**timestamp** | **datetime** |  | 
**ignored** | **bool** | True when the request had no effect. | [optional] 
**remote_push_sent** | **bool** |  | [optional] 
**message** | **str** |  | [optional] 
**errors** | **List[str]** | Per-device delivery errors when some devices could not be reached. | [optional] 

## Example

```python
from activitysmith_openapi.models.live_activity_stream_put_response import LiveActivityStreamPutResponse

# TODO update the JSON string below
json = "{}"
# create an instance of LiveActivityStreamPutResponse from a JSON string
live_activity_stream_put_response_instance = LiveActivityStreamPutResponse.from_json(json)
# print the JSON string representation of the object
print(LiveActivityStreamPutResponse.to_json())

# convert the object into a dict
live_activity_stream_put_response_dict = live_activity_stream_put_response_instance.to_dict()
# create an instance of LiveActivityStreamPutResponse from a dict
live_activity_stream_put_response_from_dict = LiveActivityStreamPutResponse.from_dict(live_activity_stream_put_response_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


