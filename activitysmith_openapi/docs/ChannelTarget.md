# ChannelTarget

Who gets the delivery. Send channels, or on a Push Notification send, users. Omit target to reach every device the API key allows.

## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**channels** | **List[str]** | Channel slugs. When omitted, API key scope determines recipients. | [optional] 
**users** | **List[str]** | Emails of team members on the account. Only their devices get the Push Notification. Supported only by POST /push-notification; every other request returns 400. Cannot be combined with channels. An email that belongs to no team member returns 400 with invalid_users. A channel-scoped API key reaches a named team member only on devices in its assigned channels. | [optional] 

## Example

```python
from activitysmith_openapi.models.channel_target import ChannelTarget

# TODO update the JSON string below
json = "{}"
# create an instance of ChannelTarget from a JSON string
channel_target_instance = ChannelTarget.from_json(json)
# print the JSON string representation of the object
print(ChannelTarget.to_json())

# convert the object into a dict
channel_target_dict = channel_target_instance.to_dict()
# create an instance of ChannelTarget from a dict
channel_target_from_dict = ChannelTarget.from_dict(channel_target_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


