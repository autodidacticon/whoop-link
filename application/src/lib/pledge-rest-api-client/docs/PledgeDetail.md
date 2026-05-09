# PledgeDetail


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**id** | **number** | Pledge ID | [default to undefined]
**user_id** | **number** | User ID who created the pledge | [default to undefined]
**amount** | **number** | Pledge amount in USD | [default to undefined]
**task_description** | **string** | Description of the fitness task | [default to undefined]
**evaluation_criterion** | [**EvaluationCriterion**](EvaluationCriterion.md) |  | [default to undefined]
**target_value** | **number** | Target value for the evaluation criterion | [default to undefined]
**target_unit** | **string** | Unit of measurement for target value | [default to undefined]
**deadline** | **string** | Pledge deadline | [default to undefined]
**status** | **string** | Current pledge status | [default to undefined]
**created_at** | **string** | Pledge creation timestamp | [default to undefined]
**updated_at** | **string** | Pledge last update timestamp | [default to undefined]
**user** | [**User**](User.md) |  | [optional] [default to undefined]
**evaluations** | [**Array&lt;PledgeEvaluation&gt;**](PledgeEvaluation.md) |  | [optional] [default to undefined]

## Example

```typescript
import { PledgeDetail } from './api';

const instance: PledgeDetail = {
    id,
    user_id,
    amount,
    task_description,
    evaluation_criterion,
    target_value,
    target_unit,
    deadline,
    status,
    created_at,
    updated_at,
    user,
    evaluations,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
