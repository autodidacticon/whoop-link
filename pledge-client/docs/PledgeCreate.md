# PledgeCreate


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**amount** | **decimal.Decimal** | Pledge amount in USD (decimal string for precision, min 0.01, max 10000) | 
**task_description** | **str** | Description of the fitness task | 
**evaluation_criterion** | [**EvaluationCriterion**](EvaluationCriterion.md) |  | 
**target_value** | **float** | Target value for the evaluation criterion | 
**target_unit** | **str** | Unit of measurement for target value | 
**deadline** | **datetime** | Pledge deadline (must be 24H-1week in future) | 

## Example

```python
from pledge_api.models.pledge_create import PledgeCreate

# TODO update the JSON string below
json = "{}"
# create an instance of PledgeCreate from a JSON string
pledge_create_instance = PledgeCreate.from_json(json)
# print the JSON string representation of the object
print(PledgeCreate.to_json())

# convert the object into a dict
pledge_create_dict = pledge_create_instance.to_dict()
# create an instance of PledgeCreate from a dict
pledge_create_from_dict = PledgeCreate.from_dict(pledge_create_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


