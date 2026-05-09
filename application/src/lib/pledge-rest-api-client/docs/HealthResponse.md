# HealthResponse


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**status** | **string** | API health status | [default to undefined]
**timestamp** | **string** | Health check timestamp | [default to undefined]
**services** | [**HealthResponseServices**](HealthResponseServices.md) |  | [optional] [default to undefined]

## Example

```typescript
import { HealthResponse } from './api';

const instance: HealthResponse = {
    status,
    timestamp,
    services,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
