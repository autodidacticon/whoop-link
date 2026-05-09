# pledge_api.UsersApi

All URIs are relative to *https://api.whoop-link.com/v1*

Method | HTTP request | Description
------------- | ------------- | -------------
[**get_current_user**](UsersApi.md#get_current_user) | **GET** /users/me | Get current user profile
[**get_user_by_id**](UsersApi.md#get_user_by_id) | **GET** /users/{user_id} | Get user by ID
[**get_user_workouts**](UsersApi.md#get_user_workouts) | **GET** /users/{user_id}/workout | Get user&#39;s workout data from Whoop
[**list_users**](UsersApi.md#list_users) | **GET** /users | List all users
[**update_current_user**](UsersApi.md#update_current_user) | **PUT** /users/me | Update current user profile


# **get_current_user**
> User get_current_user()

Get current user profile

Retrieve the authenticated user's profile information

### Example

* Bearer (JWT) Authentication (BearerAuth):

```python
import pledge_api
from pledge_api.models.user import User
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
    api_instance = pledge_api.UsersApi(api_client)

    try:
        # Get current user profile
        api_response = await api_instance.get_current_user()
        print("The response of UsersApi->get_current_user:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling UsersApi->get_current_user: %s\n" % e)
```



### Parameters

This endpoint does not need any parameter.

### Return type

[**User**](User.md)

### Authorization

[BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | User profile retrieved successfully |  -  |
**401** | Unauthorized access |  -  |
**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **get_user_by_id**
> UserDetail get_user_by_id(user_id)

Get user by ID

Retrieve a specific user's profile and statistics

### Example

* OAuth Authentication (OAuth2):
* Bearer (JWT) Authentication (BearerAuth):

```python
import pledge_api
from pledge_api.models.user_detail import UserDetail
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

configuration.access_token = os.environ["ACCESS_TOKEN"]

# Configure Bearer authorization (JWT): BearerAuth
configuration = pledge_api.Configuration(
    access_token = os.environ["BEARER_TOKEN"]
)

# Enter a context with an instance of the API client
async with pledge_api.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = pledge_api.UsersApi(api_client)
    user_id = 56 # int | User ID

    try:
        # Get user by ID
        api_response = await api_instance.get_user_by_id(user_id)
        print("The response of UsersApi->get_user_by_id:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling UsersApi->get_user_by_id: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **user_id** | **int**| User ID | 

### Return type

[**UserDetail**](UserDetail.md)

### Authorization

[OAuth2](../README.md#OAuth2), [BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | User retrieved successfully |  -  |
**404** | Resource not found |  -  |
**401** | Unauthorized access |  -  |
**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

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
    api_instance = pledge_api.UsersApi(api_client)
    user_id = 56 # int | User ID
    start = '2024-01-01T00:00:00.000Z' # datetime | Start time for workout data range in ISO 8601 format (e.g., 2024-01-01T00:00:00.000Z). If not provided, defaults to 7 days ago. (optional)
    end = '2024-01-08T00:00:00.000Z' # datetime | End time for workout data range in ISO 8601 format (e.g., 2024-01-08T00:00:00.000Z). If not provided, defaults to current time. (optional)
    limit = 25 # int | Maximum number of workouts to return (1-50) (optional) (default to 25)
    next_token = 'next_token_example' # str | Pagination token for retrieving the next set of results (optional)

    try:
        # Get user's workout data from Whoop
        api_response = await api_instance.get_user_workouts(user_id, start=start, end=end, limit=limit, next_token=next_token)
        print("The response of UsersApi->get_user_workouts:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling UsersApi->get_user_workouts: %s\n" % e)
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

# **list_users**
> UserListResponse list_users(page=page, limit=limit, sort_by=sort_by, sort_order=sort_order, search=search)

List all users

Retrieve a paginated list of all users with optional filtering

### Example

* OAuth Authentication (OAuth2):
* Bearer (JWT) Authentication (BearerAuth):

```python
import pledge_api
from pledge_api.models.user_list_response import UserListResponse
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

configuration.access_token = os.environ["ACCESS_TOKEN"]

# Configure Bearer authorization (JWT): BearerAuth
configuration = pledge_api.Configuration(
    access_token = os.environ["BEARER_TOKEN"]
)

# Enter a context with an instance of the API client
async with pledge_api.ApiClient(configuration) as api_client:
    # Create an instance of the API class
    api_instance = pledge_api.UsersApi(api_client)
    page = 1 # int | Page number for pagination (optional) (default to 1)
    limit = 20 # int | Number of users per page (optional) (default to 20)
    sort_by = completion_rate # str | Field to sort by (optional) (default to completion_rate)
    sort_order = desc # str | Sort order (optional) (default to desc)
    search = 'search_example' # str | Search by username or email (optional)

    try:
        # List all users
        api_response = await api_instance.list_users(page=page, limit=limit, sort_by=sort_by, sort_order=sort_order, search=search)
        print("The response of UsersApi->list_users:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling UsersApi->list_users: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **page** | **int**| Page number for pagination | [optional] [default to 1]
 **limit** | **int**| Number of users per page | [optional] [default to 20]
 **sort_by** | **str**| Field to sort by | [optional] [default to completion_rate]
 **sort_order** | **str**| Sort order | [optional] [default to desc]
 **search** | **str**| Search by username or email | [optional] 

### Return type

[**UserListResponse**](UserListResponse.md)

### Authorization

[OAuth2](../README.md#OAuth2), [BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Users retrieved successfully |  -  |
**401** | Unauthorized access |  -  |
**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **update_current_user**
> User update_current_user(user_update)

Update current user profile

Update the authenticated user's profile information

### Example

* Bearer (JWT) Authentication (BearerAuth):

```python
import pledge_api
from pledge_api.models.user import User
from pledge_api.models.user_update import UserUpdate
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
    api_instance = pledge_api.UsersApi(api_client)
    user_update = pledge_api.UserUpdate() # UserUpdate | 

    try:
        # Update current user profile
        api_response = await api_instance.update_current_user(user_update)
        print("The response of UsersApi->update_current_user:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling UsersApi->update_current_user: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **user_update** | [**UserUpdate**](UserUpdate.md)|  | 

### Return type

[**User**](User.md)

### Authorization

[BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | User profile updated successfully |  -  |
**400** | Bad request |  -  |
**401** | Unauthorized access |  -  |
**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

