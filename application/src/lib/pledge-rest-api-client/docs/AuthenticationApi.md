# AuthenticationApi

All URIs are relative to *https://api.whoop-link.com/v1*

|Method | HTTP request | Description|
|------------- | ------------- | -------------|
|[**handleWhoopCallback**](#handlewhoopcallback) | **GET** /auth/whoop/callback | Handle Whoop OAuth callback|
|[**initiateWhoopAuth**](#initiatewhoopauth) | **GET** /auth/whoop/authorize | Initiate Whoop OAuth flow|
|[**logout**](#logout) | **POST** /auth/logout | Logout user|
|[**refreshToken**](#refreshtoken) | **POST** /auth/refresh | Refresh access token|

# **handleWhoopCallback**
> AuthResponse handleWhoopCallback()

Processes the OAuth callback from Whoop and creates user session

### Example

```typescript
import {
    AuthenticationApi,
    Configuration
} from './api';

const configuration = new Configuration();
const apiInstance = new AuthenticationApi(configuration);

let code: string; //Authorization code from Whoop (default to undefined)
let state: string; //State parameter for security validation (optional) (default to undefined)

const { status, data } = await apiInstance.handleWhoopCallback(
    code,
    state
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **code** | [**string**] | Authorization code from Whoop | defaults to undefined|
| **state** | [**string**] | State parameter for security validation | (optional) defaults to undefined|


### Return type

**AuthResponse**

### Authorization

[OAuth2](../README.md#OAuth2), [BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json


### HTTP response details
| Status code | Description | Response headers |
|-------------|-------------|------------------|
|**200** | Successful authentication |  -  |
|**400** | Bad request |  -  |
|**401** | Unauthorized access |  -  |
|**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **initiateWhoopAuth**
> initiateWhoopAuth()

Redirects user to Whoop OAuth authorization page

### Example

```typescript
import {
    AuthenticationApi,
    Configuration
} from './api';

const configuration = new Configuration();
const apiInstance = new AuthenticationApi(configuration);

let redirectUri: string; //Callback URL for OAuth flow (default to undefined)
let state: string; //Optional state parameter for security (optional) (default to undefined)

const { status, data } = await apiInstance.initiateWhoopAuth(
    redirectUri,
    state
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **redirectUri** | [**string**] | Callback URL for OAuth flow | defaults to undefined|
| **state** | [**string**] | Optional state parameter for security | (optional) defaults to undefined|


### Return type

void (empty response body)

### Authorization

[OAuth2](../README.md#OAuth2), [BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json


### HTTP response details
| Status code | Description | Response headers |
|-------------|-------------|------------------|
|**302** | Redirect to Whoop authorization page |  * Location - Whoop OAuth authorization URL <br>  |
|**400** | Bad request |  -  |
|**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **logout**
> SuccessResponse logout()

Invalidate user session and tokens

### Example

```typescript
import {
    AuthenticationApi,
    Configuration
} from './api';

const configuration = new Configuration();
const apiInstance = new AuthenticationApi(configuration);

const { status, data } = await apiInstance.logout();
```

### Parameters
This endpoint does not have any parameters.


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
|**200** | Successfully logged out |  -  |
|**401** | Unauthorized access |  -  |
|**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **refreshToken**
> AuthResponse refreshToken(refreshTokenRequest)

Refresh expired access token using refresh token

### Example

```typescript
import {
    AuthenticationApi,
    Configuration,
    RefreshTokenRequest
} from './api';

const configuration = new Configuration();
const apiInstance = new AuthenticationApi(configuration);

let refreshTokenRequest: RefreshTokenRequest; //

const { status, data } = await apiInstance.refreshToken(
    refreshTokenRequest
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **refreshTokenRequest** | **RefreshTokenRequest**|  | |


### Return type

**AuthResponse**

### Authorization

[OAuth2](../README.md#OAuth2), [BearerAuth](../README.md#BearerAuth)

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json


### HTTP response details
| Status code | Description | Response headers |
|-------------|-------------|------------------|
|**200** | Token refreshed successfully |  -  |
|**401** | Unauthorized access |  -  |
|**500** | Internal server error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

