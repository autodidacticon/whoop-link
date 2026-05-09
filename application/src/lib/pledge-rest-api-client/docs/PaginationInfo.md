# PaginationInfo


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**page** | **number** | Current page number | [default to undefined]
**limit** | **number** | Number of items per page | [default to undefined]
**total** | **number** | Total number of items | [default to undefined]
**pages** | **number** | Total number of pages | [default to undefined]
**has_next** | **boolean** | Whether there is a next page | [default to undefined]
**has_prev** | **boolean** | Whether there is a previous page | [default to undefined]

## Example

```typescript
import { PaginationInfo } from './api';

const instance: PaginationInfo = {
    page,
    limit,
    total,
    pages,
    has_next,
    has_prev,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
