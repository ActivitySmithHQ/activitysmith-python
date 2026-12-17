# ScheduledSendListResponse


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**scheduled** | [**List[ScheduledSend]**](ScheduledSend.md) |  | 
**meta** | [**ScheduledSendListResponseMeta**](ScheduledSendListResponseMeta.md) |  | 
**server_time** | **datetime** | The server&#39;s clock. Compare it with &#x60;send_at&#x60; to see how long is left. | 

## Example

```python
from activitysmith_openapi.models.scheduled_send_list_response import ScheduledSendListResponse

# TODO update the JSON string below
json = "{}"
# create an instance of ScheduledSendListResponse from a JSON string
scheduled_send_list_response_instance = ScheduledSendListResponse.from_json(json)
# print the JSON string representation of the object
print(ScheduledSendListResponse.to_json())

# convert the object into a dict
scheduled_send_list_response_dict = scheduled_send_list_response_instance.to_dict()
# create an instance of ScheduledSendListResponse from a dict
scheduled_send_list_response_from_dict = ScheduledSendListResponse.from_dict(scheduled_send_list_response_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


