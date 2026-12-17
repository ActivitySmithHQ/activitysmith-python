# ScheduledSendListResponseMeta


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**total** | **int** | Scheduled sends matching the filters. | 
**limit** | **int** |  | 
**offset** | **int** |  | 
**has_more** | **bool** |  | 
**next_offset** | **int** | Offset for the next page, or null on the last page. | 

## Example

```python
from activitysmith_openapi.models.scheduled_send_list_response_meta import ScheduledSendListResponseMeta

# TODO update the JSON string below
json = "{}"
# create an instance of ScheduledSendListResponseMeta from a JSON string
scheduled_send_list_response_meta_instance = ScheduledSendListResponseMeta.from_json(json)
# print the JSON string representation of the object
print(ScheduledSendListResponseMeta.to_json())

# convert the object into a dict
scheduled_send_list_response_meta_dict = scheduled_send_list_response_meta_instance.to_dict()
# create an instance of ScheduledSendListResponseMeta from a dict
scheduled_send_list_response_meta_from_dict = ScheduledSendListResponseMeta.from_dict(scheduled_send_list_response_meta_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


