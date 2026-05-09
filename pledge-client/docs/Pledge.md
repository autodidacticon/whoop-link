# Pledge


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**id** | **int** | Pledge ID | 
**user_id** | **int** | User ID who created the pledge | 
**amount** | **decimal.Decimal** | Pledge amount in USD (decimal string for precision) | 
**task_description** | **str** | Description of the fitness task | 
**evaluation_criterion** | [**EvaluationCriterion**](EvaluationCriterion.md) |  | 
**target_value** | **float** | Target value for the evaluation criterion | 
**target_unit** | **str** | Unit of measurement for target value | 
**deadline** | **datetime** | Pledge deadline | 
**status** | **str** | Current pledge status | 
**created_at** | **datetime** | Pledge creation timestamp | 
**updated_at** | **datetime** | Pledge last update timestamp | 

## Example

```python
from pledge_api.models.pledge import Pledge

# TODO update the JSON string below
json = "{}"
# create an instance of Pledge from a JSON string
pledge_instance = Pledge.from_json(json)
# print the JSON string representation of the object
print(Pledge.to_json())

# convert the object into a dict
pledge_dict = pledge_instance.to_dict()
# create an instance of Pledge from a dict
pledge_from_dict = Pledge.from_dict(pledge_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


