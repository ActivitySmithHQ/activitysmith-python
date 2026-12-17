# activitysmith_openapi.SchedulingApi

All URIs are relative to *https://activitysmith.com/api*

Method | HTTP request | Description
------------- | ------------- | -------------
[**cancel_scheduled_send**](SchedulingApi.md#cancel_scheduled_send) | **DELETE** /scheduled/{schedule_id} | Cancel a scheduled send
[**get_scheduled_send**](SchedulingApi.md#get_scheduled_send) | **GET** /scheduled/{schedule_id} | Get a scheduled send
[**list_scheduled_sends**](SchedulingApi.md#list_scheduled_sends) | **GET** /scheduled | List scheduled sends


# **cancel_scheduled_send**
> ScheduledSendCancelResponse cancel_scheduled_send(schedule_id)

Cancel a scheduled send

Cancels a scheduled send before it goes out. Cancelling one that is already cancelled returns the same response. One that was sent, failed, or is being sent right now returns `409`. To clear a Push Notification that was already sent, use `POST /push-notification/{notification_id}/dismiss`.

### Example

* Bearer (API Key) Authentication (apiKeyAuth):

```python
import activitysmith_openapi
from activitysmith_openapi.models.scheduled_send_cancel_response import ScheduledSendCancelResponse
from activitysmith_openapi.rest import ApiException
from pprint import pprint

# Defining the host is optional and defaults to https://activitysmith.com/api
# See configuration.py for a list of all supported configuration parameters.
configuration = activitysmith_openapi.Configuration(
    host = "https://activitysmith.com/api"
)

# The client must configure the authentication and authorization parameters
# in accordance with the API server security policy.
# Examples for each auth method are provided below, use the example that
# satisfies your auth use case.

# Configure Bearer authorization (API Key): apiKeyAuth
configuration = activitysmith_openapi.Configuration(
    access_token = os.environ["BEARER_TOKEN"]
)

# Enter a context with an instance of the API client
with activitysmith_openapi.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = activitysmith_openapi.SchedulingApi(api_client)
    schedule_id = 'schedule_id_example' # str | The `schedule_id` returned when it was scheduled.

    try:
        # Cancel a scheduled send
        api_response = api_instance.cancel_scheduled_send(schedule_id)
        print("The response of SchedulingApi->cancel_scheduled_send:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling SchedulingApi->cancel_scheduled_send: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **schedule_id** | **str**| The &#x60;schedule_id&#x60; returned when it was scheduled. | 

### Return type

[**ScheduledSendCancelResponse**](ScheduledSendCancelResponse.md)

### Authorization

[apiKeyAuth](../README.md#apiKeyAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Cancelled |  * RateLimit - Current request quotas using IETF draft-8 structured fields. Each named policy includes r (remaining requests) and t (seconds until reset). Multiple policies may apply. <br>  * RateLimit-Policy - Each named policy includes q (request quota) and w (window in seconds). Each feature has an independent IP limit of 600 requests per 60 seconds. Independent account limits per 60 seconds are: Push Notifications 60, badges 60, Live Activities 300, and metric updates 300. <br>  |
**404** | Scheduled send not found |  * RateLimit - Current request quotas using IETF draft-8 structured fields. Each named policy includes r (remaining requests) and t (seconds until reset). Multiple policies may apply. <br>  * RateLimit-Policy - Each named policy includes q (request quota) and w (window in seconds). Each feature has an independent IP limit of 600 requests per 60 seconds. Independent account limits per 60 seconds are: Push Notifications 60, badges 60, Live Activities 300, and metric updates 300. <br>  |
**409** | Already sent, failed, or being sent |  * RateLimit - Current request quotas using IETF draft-8 structured fields. Each named policy includes r (remaining requests) and t (seconds until reset). Multiple policies may apply. <br>  * RateLimit-Policy - Each named policy includes q (request quota) and w (window in seconds). Each feature has an independent IP limit of 600 requests per 60 seconds. Independent account limits per 60 seconds are: Push Notifications 60, badges 60, Live Activities 300, and metric updates 300. <br>  |
**429** | Rate limit exceeded |  * RateLimit - Current request quotas using IETF draft-8 structured fields. Each named policy includes r (remaining requests) and t (seconds until reset). Multiple policies may apply. <br>  * RateLimit-Policy - Each named policy includes q (request quota) and w (window in seconds). Each feature has an independent IP limit of 600 requests per 60 seconds. Independent account limits per 60 seconds are: Push Notifications 60, badges 60, Live Activities 300, and metric updates 300. <br>  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **get_scheduled_send**
> ScheduledSendDetailResponse get_scheduled_send(schedule_id)

Get a scheduled send

Returns one scheduled send with its status. After it goes out, it also has the result: the `notification_id` or `activity_id` it created, or why it failed.

### Example

* Bearer (API Key) Authentication (apiKeyAuth):

```python
import activitysmith_openapi
from activitysmith_openapi.models.scheduled_send_detail_response import ScheduledSendDetailResponse
from activitysmith_openapi.rest import ApiException
from pprint import pprint

# Defining the host is optional and defaults to https://activitysmith.com/api
# See configuration.py for a list of all supported configuration parameters.
configuration = activitysmith_openapi.Configuration(
    host = "https://activitysmith.com/api"
)

# The client must configure the authentication and authorization parameters
# in accordance with the API server security policy.
# Examples for each auth method are provided below, use the example that
# satisfies your auth use case.

# Configure Bearer authorization (API Key): apiKeyAuth
configuration = activitysmith_openapi.Configuration(
    access_token = os.environ["BEARER_TOKEN"]
)

# Enter a context with an instance of the API client
with activitysmith_openapi.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = activitysmith_openapi.SchedulingApi(api_client)
    schedule_id = 'schedule_id_example' # str | The `schedule_id` returned when it was scheduled.

    try:
        # Get a scheduled send
        api_response = api_instance.get_scheduled_send(schedule_id)
        print("The response of SchedulingApi->get_scheduled_send:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling SchedulingApi->get_scheduled_send: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **schedule_id** | **str**| The &#x60;schedule_id&#x60; returned when it was scheduled. | 

### Return type

[**ScheduledSendDetailResponse**](ScheduledSendDetailResponse.md)

### Authorization

[apiKeyAuth](../README.md#apiKeyAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | The scheduled send |  * RateLimit - Current request quotas using IETF draft-8 structured fields. Each named policy includes r (remaining requests) and t (seconds until reset). Multiple policies may apply. <br>  * RateLimit-Policy - Each named policy includes q (request quota) and w (window in seconds). Each feature has an independent IP limit of 600 requests per 60 seconds. Independent account limits per 60 seconds are: Push Notifications 60, badges 60, Live Activities 300, and metric updates 300. <br>  |
**404** | Scheduled send not found |  * RateLimit - Current request quotas using IETF draft-8 structured fields. Each named policy includes r (remaining requests) and t (seconds until reset). Multiple policies may apply. <br>  * RateLimit-Policy - Each named policy includes q (request quota) and w (window in seconds). Each feature has an independent IP limit of 600 requests per 60 seconds. Independent account limits per 60 seconds are: Push Notifications 60, badges 60, Live Activities 300, and metric updates 300. <br>  |
**429** | Rate limit exceeded |  * RateLimit - Current request quotas using IETF draft-8 structured fields. Each named policy includes r (remaining requests) and t (seconds until reset). Multiple policies may apply. <br>  * RateLimit-Policy - Each named policy includes q (request quota) and w (window in seconds). Each feature has an independent IP limit of 600 requests per 60 seconds. Independent account limits per 60 seconds are: Push Notifications 60, badges 60, Live Activities 300, and metric updates 300. <br>  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **list_scheduled_sends**
> ScheduledSendListResponse list_scheduled_sends(status=status, kind=kind, stream_key=stream_key, limit=limit, offset=offset)

List scheduled sends

Lists the Push Notifications and Live Activity updates you scheduled with `send_at` or `send_in_seconds`. Each one has its send time, status, and result. Filtered by `status=scheduled` or `status=sending`, the list starts with the soonest send. Otherwise it starts with the latest. ActivitySmith keeps finished ones for 30 days.  `server_time` is the server's clock. Compare it with `send_at` to see how long is left, even if your own clock is off. An API key limited to Channels sees only what it scheduled.

### Example

* Bearer (API Key) Authentication (apiKeyAuth):

```python
import activitysmith_openapi
from activitysmith_openapi.models.scheduled_send_list_response import ScheduledSendListResponse
from activitysmith_openapi.rest import ApiException
from pprint import pprint

# Defining the host is optional and defaults to https://activitysmith.com/api
# See configuration.py for a list of all supported configuration parameters.
configuration = activitysmith_openapi.Configuration(
    host = "https://activitysmith.com/api"
)

# The client must configure the authentication and authorization parameters
# in accordance with the API server security policy.
# Examples for each auth method are provided below, use the example that
# satisfies your auth use case.

# Configure Bearer authorization (API Key): apiKeyAuth
configuration = activitysmith_openapi.Configuration(
    access_token = os.environ["BEARER_TOKEN"]
)

# Enter a context with an instance of the API client
with activitysmith_openapi.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = activitysmith_openapi.SchedulingApi(api_client)
    status = 'status_example' # str | Only return scheduled sends with this status. Use `scheduled` to see what is still waiting. Omit for all. (optional)
    kind = 'kind_example' # str | Only return this kind of scheduled send. Omit for all. (optional)
    stream_key = 'stream_key_example' # str | Only return updates for this Live Activity stream. (optional)
    limit = 50 # int | Maximum scheduled sends to return. (optional) (default to 50)
    offset = 0 # int | Scheduled sends to skip. Use `meta.next_offset` from the previous page. (optional) (default to 0)

    try:
        # List scheduled sends
        api_response = api_instance.list_scheduled_sends(status=status, kind=kind, stream_key=stream_key, limit=limit, offset=offset)
        print("The response of SchedulingApi->list_scheduled_sends:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling SchedulingApi->list_scheduled_sends: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **status** | **str**| Only return scheduled sends with this status. Use &#x60;scheduled&#x60; to see what is still waiting. Omit for all. | [optional] 
 **kind** | **str**| Only return this kind of scheduled send. Omit for all. | [optional] 
 **stream_key** | **str**| Only return updates for this Live Activity stream. | [optional] 
 **limit** | **int**| Maximum scheduled sends to return. | [optional] [default to 50]
 **offset** | **int**| Scheduled sends to skip. Use &#x60;meta.next_offset&#x60; from the previous page. | [optional] [default to 0]

### Return type

[**ScheduledSendListResponse**](ScheduledSendListResponse.md)

### Authorization

[apiKeyAuth](../README.md#apiKeyAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Scheduled sends |  * RateLimit - Current request quotas using IETF draft-8 structured fields. Each named policy includes r (remaining requests) and t (seconds until reset). Multiple policies may apply. <br>  * RateLimit-Policy - Each named policy includes q (request quota) and w (window in seconds). Listing devices has an IP limit of 600 requests and an account limit of 60 requests per 60 seconds. <br>  |
**400** | Invalid filter |  * RateLimit - Current request quotas using IETF draft-8 structured fields. Each named policy includes r (remaining requests) and t (seconds until reset). Multiple policies may apply. <br>  * RateLimit-Policy - Each named policy includes q (request quota) and w (window in seconds). Each feature has an independent IP limit of 600 requests per 60 seconds. Independent account limits per 60 seconds are: Push Notifications 60, badges 60, Live Activities 300, and metric updates 300. <br>  |
**429** | Rate limit exceeded |  * RateLimit - Current request quotas using IETF draft-8 structured fields. Each named policy includes r (remaining requests) and t (seconds until reset). Multiple policies may apply. <br>  * RateLimit-Policy - Each named policy includes q (request quota) and w (window in seconds). Each feature has an independent IP limit of 600 requests per 60 seconds. Independent account limits per 60 seconds are: Push Notifications 60, badges 60, Live Activities 300, and metric updates 300. <br>  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

