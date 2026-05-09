# PledgeStatusUpdate


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**status** | **str** | New pledge status | 

## Example

```python
from pledge_api.models.pledge_status_update import PledgeStatusUpdate

# TODO update the JSON string below
json = "{}"
# create an instance of PledgeStatusUpdate from a JSON string
pledge_status_update_instance = PledgeStatusUpdate.from_json(json)
# print the JSON string representation of the object
print(PledgeStatusUpdate.to_json())

# convert the object into a dict
pledge_status_update_dict = pledge_status_update_instance.to_dict()
# create an instance of PledgeStatusUpdate from a dict
pledge_status_update_from_dict = PledgeStatusUpdate.from_dict(pledge_status_update_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


