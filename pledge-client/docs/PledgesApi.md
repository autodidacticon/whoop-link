# pledge_api.PledgesApi

All URIs are relative to *https://api.whoop-link.com/v1*

Method | HTTP request | Description
------------- | ------------- | -------------
[**cancel_pledge**](PledgesApi.md#cancel_pledge) | **DELETE** /pledges/{pledge_id} | Cancel pledge
[**create_pledge**](PledgesApi.md#create_pledge) | **POST** /pledges | Create a new pledge
[**get_pledge_by_id**](PledgesApi.md#get_pledge_by_id) | **GET** /pledges/{pledge_id} | Get pledge by ID
[**list_pledges**](PledgesApi.md#list_pledges) | **GET** /pledges | List pledges
[**patch_pledge**](PledgesApi.md#patch_pledge) | **PATCH** /pledges/{pledge_id} | Partially update pledge
[**update_pledge**](PledgesApi.md#update_pledge) | **PUT** /pledges/{pledge_id} | Update pledge


# **cancel_pledge**
> SuccessResponse cancel_pledge(pledge_id)

Cancel pledge

Cancel an active pledge (only allowed by the owner)

### Example

* Bearer (JWT) Authentication (BearerAuth):

```python
import pledge_api
from pledge_api.models.success_response import SuccessResponse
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
    api_instance = pledge_api.PledgesApi(api_client)
    pledge_id = 56 # int | Pledge ID

    try:
        # Cancel pledge
        api_response = await api_instance.cancel_pledge(pledge_id)
        print("The response of PledgesApi->cancel_pledge:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling PledgesApi->cancel_pledge: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **pledge_id** | **int**| Pledge ID | 

### Return type

[**SuccessResponse**](SuccessResponse.md)

### Authorization

[BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Pledge cancelled successfully |  -  |
**400** | Bad request |  -  |
**401** | Unauthorized access |  -  |
**403** | Forbidden access |  -  |
**404** | Resource not found |  -  |
**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **create_pledge**
> Pledge create_pledge(pledge_create)

Create a new pledge

Create a new fitness pledge for the authenticated user

### Example

* Bearer (JWT) Authentication (BearerAuth):

```python
import pledge_api
from pledge_api.models.pledge import Pledge
from pledge_api.models.pledge_create import PledgeCreate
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
    api_instance = pledge_api.PledgesApi(api_client)
    pledge_create = pledge_api.PledgeCreate() # PledgeCreate | 

    try:
        # Create a new pledge
        api_response = await api_instance.create_pledge(pledge_create)
        print("The response of PledgesApi->create_pledge:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling PledgesApi->create_pledge: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **pledge_create** | [**PledgeCreate**](PledgeCreate.md)|  | 

### Return type

[**Pledge**](Pledge.md)

### Authorization

[BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**201** | Pledge created successfully |  -  |
**400** | Bad request |  -  |
**401** | Unauthorized access |  -  |
**422** | Validation error |  -  |
**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **get_pledge_by_id**
> PledgeDetail get_pledge_by_id(pledge_id)

Get pledge by ID

Retrieve a specific pledge with its details and evaluation history

### Example

* OAuth Authentication (OAuth2):
* Bearer (JWT) Authentication (BearerAuth):

```python
import pledge_api
from pledge_api.models.pledge_detail import PledgeDetail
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
    api_instance = pledge_api.PledgesApi(api_client)
    pledge_id = 56 # int | Pledge ID

    try:
        # Get pledge by ID
        api_response = await api_instance.get_pledge_by_id(pledge_id)
        print("The response of PledgesApi->get_pledge_by_id:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling PledgesApi->get_pledge_by_id: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **pledge_id** | **int**| Pledge ID | 

### Return type

[**PledgeDetail**](PledgeDetail.md)

### Authorization

[OAuth2](../README.md#OAuth2), [BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Pledge retrieved successfully |  -  |
**404** | Resource not found |  -  |
**401** | Unauthorized access |  -  |
**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **list_pledges**
> PledgeListResponse list_pledges(page=page, limit=limit, status=status, user_id=user_id, evaluation_criterion=evaluation_criterion, sort_by=sort_by, sort_order=sort_order)

List pledges

Retrieve a paginated list of pledges with optional filtering

### Example

* OAuth Authentication (OAuth2):
* Bearer (JWT) Authentication (BearerAuth):

```python
import pledge_api
from pledge_api.models.evaluation_criterion import EvaluationCriterion
from pledge_api.models.pledge_list_response import PledgeListResponse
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
    api_instance = pledge_api.PledgesApi(api_client)
    page = 1 # int | Page number for pagination (optional) (default to 1)
    limit = 20 # int | Number of pledges per page (optional) (default to 20)
    status = 'status_example' # str | Filter by pledge status (optional)
    user_id = 56 # int |  (optional)
    evaluation_criterion = pledge_api.EvaluationCriterion() # EvaluationCriterion | Filter by evaluation criterion (optional)
    sort_by = created_at # str | Field to sort by (optional) (default to created_at)
    sort_order = desc # str | Sort order (optional) (default to desc)

    try:
        # List pledges
        api_response = await api_instance.list_pledges(page=page, limit=limit, status=status, user_id=user_id, evaluation_criterion=evaluation_criterion, sort_by=sort_by, sort_order=sort_order)
        print("The response of PledgesApi->list_pledges:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling PledgesApi->list_pledges: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **page** | **int**| Page number for pagination | [optional] [default to 1]
 **limit** | **int**| Number of pledges per page | [optional] [default to 20]
 **status** | **str**| Filter by pledge status | [optional] 
 **user_id** | **int**|  | [optional] 
 **evaluation_criterion** | [**EvaluationCriterion**](.md)| Filter by evaluation criterion | [optional] 
 **sort_by** | **str**| Field to sort by | [optional] [default to created_at]
 **sort_order** | **str**| Sort order | [optional] [default to desc]

### Return type

[**PledgeListResponse**](PledgeListResponse.md)

### Authorization

[OAuth2](../README.md#OAuth2), [BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Pledges retrieved successfully |  -  |
**401** | Unauthorized access |  -  |
**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **patch_pledge**
> Pledge patch_pledge(pledge_id, pledge_status_update)

Partially update pledge

Update specific fields of a pledge. Status updates require admin privileges.

### Example

* Bearer (JWT) Authentication (BearerAuth):

```python
import pledge_api
from pledge_api.models.pledge import Pledge
from pledge_api.models.pledge_status_update import PledgeStatusUpdate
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
    api_instance = pledge_api.PledgesApi(api_client)
    pledge_id = 56 # int | Pledge ID
    pledge_status_update = pledge_api.PledgeStatusUpdate() # PledgeStatusUpdate | 

    try:
        # Partially update pledge
        api_response = await api_instance.patch_pledge(pledge_id, pledge_status_update)
        print("The response of PledgesApi->patch_pledge:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling PledgesApi->patch_pledge: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **pledge_id** | **int**| Pledge ID | 
 **pledge_status_update** | [**PledgeStatusUpdate**](PledgeStatusUpdate.md)|  | 

### Return type

[**Pledge**](Pledge.md)

### Authorization

[BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Pledge updated successfully |  -  |
**400** | Bad request |  -  |
**401** | Unauthorized access |  -  |
**403** | Forbidden access |  -  |
**404** | Resource not found |  -  |
**422** | Validation error |  -  |
**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **update_pledge**
> Pledge update_pledge(pledge_id, pledge_update)

Update pledge

Update a pledge (only allowed for active pledges and by the owner)

### Example

* Bearer (JWT) Authentication (BearerAuth):

```python
import pledge_api
from pledge_api.models.pledge import Pledge
from pledge_api.models.pledge_update import PledgeUpdate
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
    api_instance = pledge_api.PledgesApi(api_client)
    pledge_id = 56 # int | Pledge ID
    pledge_update = pledge_api.PledgeUpdate() # PledgeUpdate | 

    try:
        # Update pledge
        api_response = await api_instance.update_pledge(pledge_id, pledge_update)
        print("The response of PledgesApi->update_pledge:\n")
        pprint(api_response)
    except Exception as e:
        print("Exception when calling PledgesApi->update_pledge: %s\n" % e)
```



### Parameters


Name | Type | Description  | Notes
------------- | ------------- | ------------- | -------------
 **pledge_id** | **int**| Pledge ID | 
 **pledge_update** | [**PledgeUpdate**](PledgeUpdate.md)|  | 

### Return type

[**Pledge**](Pledge.md)

### Authorization

[BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json

### HTTP response details

| Status code | Description | Response headers |
|-------------|-------------|------------------|
**200** | Pledge updated successfully |  -  |
**400** | Bad request |  -  |
**401** | Unauthorized access |  -  |
**403** | Forbidden access |  -  |
**404** | Resource not found |  -  |
**422** | Validation error |  -  |
**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

