# PledgesApi

All URIs are relative to *https://api.whoop-link.com/v1*

|Method | HTTP request | Description|
|------------- | ------------- | -------------|
|[**cancelPledge**](#cancelpledge) | **DELETE** /pledges/{pledge_id} | Cancel pledge|
|[**createPledge**](#createpledge) | **POST** /pledges | Create a new pledge|
|[**getPledgeById**](#getpledgebyid) | **GET** /pledges/{pledge_id} | Get pledge by ID|
|[**listPledges**](#listpledges) | **GET** /pledges | List pledges|
|[**updatePledge**](#updatepledge) | **PUT** /pledges/{pledge_id} | Update pledge|

# **cancelPledge**
> SuccessResponse cancelPledge()

Cancel an active pledge (only allowed by the owner)

### Example

```typescript
import {
    PledgesApi,
    Configuration
} from './api';

const configuration = new Configuration();
const apiInstance = new PledgesApi(configuration);

let pledgeId: number; //Pledge ID (default to undefined)

const { status, data } = await apiInstance.cancelPledge(
    pledgeId
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **pledgeId** | [**number**] | Pledge ID | defaults to undefined|


### Return type

**SuccessResponse**

### Authorization

[BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json


### HTTP response details
| Status code | Description | Response headers |
|-------------|-------------|------------------|
|**200** | Pledge cancelled successfully |  -  |
|**400** | Bad request |  -  |
|**401** | Unauthorized access |  -  |
|**403** | Forbidden access |  -  |
|**404** | Resource not found |  -  |
|**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **createPledge**
> Pledge createPledge(pledgeCreate)

Create a new fitness pledge for the authenticated user

### Example

```typescript
import {
    PledgesApi,
    Configuration,
    PledgeCreate
} from './api';

const configuration = new Configuration();
const apiInstance = new PledgesApi(configuration);

let pledgeCreate: PledgeCreate; //

const { status, data } = await apiInstance.createPledge(
    pledgeCreate
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **pledgeCreate** | **PledgeCreate**|  | |


### Return type

**Pledge**

### Authorization

[BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json


### HTTP response details
| Status code | Description | Response headers |
|-------------|-------------|------------------|
|**201** | Pledge created successfully |  -  |
|**400** | Bad request |  -  |
|**401** | Unauthorized access |  -  |
|**422** | Validation error |  -  |
|**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **getPledgeById**
> PledgeDetail getPledgeById()

Retrieve a specific pledge with its details and evaluation history

### Example

```typescript
import {
    PledgesApi,
    Configuration
} from './api';

const configuration = new Configuration();
const apiInstance = new PledgesApi(configuration);

let pledgeId: number; //Pledge ID (default to undefined)

const { status, data } = await apiInstance.getPledgeById(
    pledgeId
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **pledgeId** | [**number**] | Pledge ID | defaults to undefined|


### Return type

**PledgeDetail**

### Authorization

[OAuth2](../README.md#OAuth2), [BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json


### HTTP response details
| Status code | Description | Response headers |
|-------------|-------------|------------------|
|**200** | Pledge retrieved successfully |  -  |
|**404** | Resource not found |  -  |
|**401** | Unauthorized access |  -  |
|**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **listPledges**
> PledgeListResponse listPledges()

Retrieve a paginated list of pledges with optional filtering

### Example

```typescript
import {
    PledgesApi,
    Configuration
} from './api';

const configuration = new Configuration();
const apiInstance = new PledgesApi(configuration);

let page: number; //Page number for pagination (optional) (default to 1)
let limit: number; //Number of pledges per page (optional) (default to 20)
let status: 'active' | 'completed' | 'failed' | 'expired'; //Filter by pledge status (optional) (default to undefined)
let userId: number; // (optional) (default to undefined)
let evaluationCriterion: EvaluationCriterion; //Filter by evaluation criterion (optional) (default to undefined)
let sortBy: 'created_at' | 'amount' | 'deadline' | 'status'; //Field to sort by (optional) (default to 'created_at')
let sortOrder: 'asc' | 'desc'; //Sort order (optional) (default to 'desc')

const { status, data } = await apiInstance.listPledges(
    page,
    limit,
    status,
    userId,
    evaluationCriterion,
    sortBy,
    sortOrder
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **page** | [**number**] | Page number for pagination | (optional) defaults to 1|
| **limit** | [**number**] | Number of pledges per page | (optional) defaults to 20|
| **status** | [**&#39;active&#39; | &#39;completed&#39; | &#39;failed&#39; | &#39;expired&#39;**]**Array<&#39;active&#39; &#124; &#39;completed&#39; &#124; &#39;failed&#39; &#124; &#39;expired&#39;>** | Filter by pledge status | (optional) defaults to undefined|
| **userId** | [**number**] |  | (optional) defaults to undefined|
| **evaluationCriterion** | **EvaluationCriterion** | Filter by evaluation criterion | (optional) defaults to undefined|
| **sortBy** | [**&#39;created_at&#39; | &#39;amount&#39; | &#39;deadline&#39; | &#39;status&#39;**]**Array<&#39;created_at&#39; &#124; &#39;amount&#39; &#124; &#39;deadline&#39; &#124; &#39;status&#39;>** | Field to sort by | (optional) defaults to 'created_at'|
| **sortOrder** | [**&#39;asc&#39; | &#39;desc&#39;**]**Array<&#39;asc&#39; &#124; &#39;desc&#39;>** | Sort order | (optional) defaults to 'desc'|


### Return type

**PledgeListResponse**

### Authorization

[OAuth2](../README.md#OAuth2), [BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json


### HTTP response details
| Status code | Description | Response headers |
|-------------|-------------|------------------|
|**200** | Pledges retrieved successfully |  -  |
|**401** | Unauthorized access |  -  |
|**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **updatePledge**
> Pledge updatePledge(pledgeUpdate)

Update a pledge (only allowed for active pledges and by the owner)

### Example

```typescript
import {
    PledgesApi,
    Configuration,
    PledgeUpdate
} from './api';

const configuration = new Configuration();
const apiInstance = new PledgesApi(configuration);

let pledgeId: number; //Pledge ID (default to undefined)
let pledgeUpdate: PledgeUpdate; //

const { status, data } = await apiInstance.updatePledge(
    pledgeId,
    pledgeUpdate
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **pledgeUpdate** | **PledgeUpdate**|  | |
| **pledgeId** | [**number**] | Pledge ID | defaults to undefined|


### Return type

**Pledge**

### Authorization

[BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json


### HTTP response details
| Status code | Description | Response headers |
|-------------|-------------|------------------|
|**200** | Pledge updated successfully |  -  |
|**400** | Bad request |  -  |
|**401** | Unauthorized access |  -  |
|**403** | Forbidden access |  -  |
|**404** | Resource not found |  -  |
|**422** | Validation error |  -  |
|**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

