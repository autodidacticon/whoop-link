# PledgeUpdate


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**task_description** | **string** | Description of the fitness task | [optional] [default to undefined]
**target_value** | **number** | Target value for the evaluation criterion | [optional] [default to undefined]
**target_unit** | **string** | Unit of measurement for target value | [optional] [default to undefined]
**deadline** | **string** | Pledge deadline (must be 24H-1week in future) | [optional] [default to undefined]

## Example

```typescript
import { PledgeUpdate } from './api';

const instance: PledgeUpdate = {
    task_description,
    target_value,
    target_unit,
    deadline,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
