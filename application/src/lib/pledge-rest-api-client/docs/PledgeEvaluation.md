# PledgeEvaluation


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**id** | **number** | Evaluation ID | [default to undefined]
**pledge_id** | **number** | Pledge ID | [default to undefined]
**evaluated_at** | **string** | Evaluation timestamp | [default to undefined]
**result** | **string** | Evaluation result | [default to undefined]
**actual_value** | **number** | Actual value achieved | [optional] [default to undefined]
**actual_unit** | **string** | Unit of actual value | [optional] [default to undefined]
**notes** | **string** | Evaluation notes | [optional] [default to undefined]
**created_at** | **string** | Evaluation creation timestamp | [default to undefined]

## Example

```typescript
import { PledgeEvaluation } from './api';

const instance: PledgeEvaluation = {
    id,
    pledge_id,
    evaluated_at,
    result,
    actual_value,
    actual_unit,
    notes,
    created_at,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
