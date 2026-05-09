# ValidationErrorDetailsInner


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**var_field** | **str** | Field name with validation error | 
**message** | **str** | Validation error message | 
**value** | **object** | Invalid value | [optional] 

## Example

```python
from pledge_api.models.validation_error_details_inner import ValidationErrorDetailsInner

# TODO update the JSON string below
json = "{}"
# create an instance of ValidationErrorDetailsInner from a JSON string
validation_error_details_inner_instance = ValidationErrorDetailsInner.from_json(json)
# print the JSON string representation of the object
print(ValidationErrorDetailsInner.to_json())

# convert the object into a dict
validation_error_details_inner_dict = validation_error_details_inner_instance.to_dict()
# create an instance of ValidationErrorDetailsInner from a dict
validation_error_details_inner_from_dict = ValidationErrorDetailsInner.from_dict(validation_error_details_inner_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


