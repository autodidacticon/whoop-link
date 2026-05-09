# PledgeUpdate


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**task_description** | **str** | Description of the fitness task | [optional] 
**target_value** | **float** | Target value for the evaluation criterion | [optional] 
**target_unit** | **str** | Unit of measurement for target value | [optional] 
**deadline** | **datetime** | Pledge deadline (must be 24H-1week in future) | [optional] 

## Example

```python
from pledge_api.models.pledge_update import PledgeUpdate

# TODO update the JSON string below
json = "{}"
# create an instance of PledgeUpdate from a JSON string
pledge_update_instance = PledgeUpdate.from_json(json)
# print the JSON string representation of the object
print(PledgeUpdate.to_json())

# convert the object into a dict
pledge_update_dict = pledge_update_instance.to_dict()
# create an instance of PledgeUpdate from a dict
pledge_update_from_dict = PledgeUpdate.from_dict(pledge_update_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


