# pledge_api.WhoopDataApi

All URIs are relative to *https://api.whoop-link.com/v1*

Method | HTTP request | Description
------------- | ------------- | -------------
[**get_user_workouts**](WhoopDataApi.md#get_user_workouts) | **GET** /users/{user_id}/workout | Get user&#39;s workout data from Whoop


# **get_user_workouts**
> WorkoutCollection get_user_workouts(user_id, start=start, end=end, limit=limit, next_token=next_token)

Get user's workout data from Whoop

Retrieve workout data for a specific user from their connected Whoop device.
This endpoint proxies the Whoop API workout collection endpoint and requires
the user to have an active Whoop connection. The requesting user must be
either the target user or have admin privileges.

### Example

* Bearer (JWT) Authentication (BearerAuth):

```python
import pledge_api
from pledge_api.models.workout_collection import WorkoutCollection
from pledge_api.rest import ApiException
from pprint import pprint

# Defining the host is optional and defaults to https://api.whoop-link.com/v1
# See configuration.py for a list of all supported configuration parameters.
configuration = pledge_api.Configuration(
    host = "https://api.whoop-link.com/v1"
)

# The client must configure the authentication and authorization parameters
# in accordance with the API server security policy.
# Examples for each auth method are provided below, use the example that
# satisfies your auth use case.

# Configure Bearer authorization (JWT): BearerAuth
configuration = pledge_api.Configuration(
    access_token = os.environ["BEARER_TOKEN"]
)

# Enter a context with an instance of the API client
async with pledge_api.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = pledge_api.WhoopDataApi(api_client)
    user_id = 56 # int | User ID
    start = '2024-01-01T00:00:00.000Z' # datetime | Start time for workout data range in ISO 8601 format (e.g., 2024-01-01T00:00:00.000Z). If not provided, defaults to 7 days ago. (optional)
    end = '2024-01-08T00:00:00.000Z' # datetime | End time for workout data range in ISO 8601 format (e.g., 2024-01-08T00:00:00.000Z). If not provided, defaults to current time. (optional)
    limit = 25 # int | Maximum number of workouts to return (1-50) (optional) (default to 25)
    next_token = 'next_token_example' # str | Pagination token for retrieving the next set of results (optional)

    try:
        # Get user's workout data from Whoop
        api_response = await api_instance.get_user_workouts(user_id, start=start, end=end, limit=limit, next_token=next_token)
        print("The response of WhoopDataApi->get_user_workouts:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling WhoopDataApi->get_user_workouts: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **user_id** | **int**| User ID | 
 **start** | **datetime**| Start time for workout data range in ISO 8601 format (e.g., 2024-01-01T00:00:00.000Z). If not provided, defaults to 7 days ago. | [optional] 
 **end** | **datetime**| End time for workout data range in ISO 8601 format (e.g., 2024-01-08T00:00:00.000Z). If not provided, defaults to current time. | [optional] 
 **limit** | **int**| Maximum number of workouts to return (1-50) | [optional] [default to 25]
 **next_token** | **str**| Pagination token for retrieving the next set of results | [optional] 

### Return type

[**WorkoutCollection**](WorkoutCollection.md)

### Authorization

[BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Workout data retrieved successfully |  -  |
**400** | Bad request |  -  |
**401** | Unauthorized access |  -  |
**403** | Forbidden access |  -  |
**404** | Resource not found |  -  |
**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

