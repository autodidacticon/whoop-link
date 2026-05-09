# PledgeEvaluation


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**id** | **int** | Evaluation ID | 
**pledge_id** | **int** | Pledge ID | 
**evaluated_at** | **datetime** | Evaluation timestamp | 
**result** | **str** | Evaluation result | 
**actual_value** | **float** | Actual value achieved | [optional] 
**actual_unit** | **str** | Unit of actual value | [optional] 
**notes** | **str** | Evaluation notes | [optional] 
**created_at** | **datetime** | Evaluation creation timestamp | 

## Example

```python
from pledge_api.models.pledge_evaluation import PledgeEvaluation

# TODO update the JSON string below
json = "{}"
# create an instance of PledgeEvaluation from a JSON string
pledge_evaluation_instance = PledgeEvaluation.from_json(json)
# print the JSON string representation of the object
print(PledgeEvaluation.to_json())

# convert the object into a dict
pledge_evaluation_dict = pledge_evaluation_instance.to_dict()
# create an instance of PledgeEvaluation from a dict
pledge_evaluation_from_dict = PledgeEvaluation.from_dict(pledge_evaluation_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


