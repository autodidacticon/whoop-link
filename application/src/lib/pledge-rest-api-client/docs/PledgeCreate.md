# PledgeCreate


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**amount** | **number** | Pledge amount in USD | [default to undefined]
**task_description** | **string** | Description of the fitness task | [default to undefined]
**evaluation_criterion** | [**EvaluationCriterion**](EvaluationCriterion.md) |  | [default to undefined]
**target_value** | **number** | Target value for the evaluation criterion | [default to undefined]
**target_unit** | **string** | Unit of measurement for target value | [default to undefined]
**deadline** | **string** | Pledge deadline (must be 24H-1week in future) | [default to undefined]

## Example

```typescript
import { PledgeCreate } from './api';

const instance: PledgeCreate = {
    amount,
    task_description,
    evaluation_criterion,
    target_value,
    target_unit,
    deadline,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
