# UserDetail


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**id** | **number** | User ID | [default to undefined]
**username** | **string** | Username | [default to undefined]
**email** | **string** | User email | [default to undefined]
**whoop_user_id** | **string** | Whoop user ID | [optional] [default to undefined]
**whoop_connected** | **boolean** | Whether Whoop device is connected | [default to undefined]
**created_at** | **string** | User creation timestamp | [default to undefined]
**updated_at** | **string** | User last update timestamp | [default to undefined]
**pledge_stats** | [**UserPledgeStats**](UserPledgeStats.md) |  | [optional] [default to undefined]

## Example

```typescript
import { UserDetail } from './api';

const instance: UserDetail = {
    id,
    username,
    email,
    whoop_user_id,
    whoop_connected,
    created_at,
    updated_at,
    pledge_stats,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
