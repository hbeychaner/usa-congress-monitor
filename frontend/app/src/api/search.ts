import type { BillFilters } from './bills';
import { apiGet } from './client';
import { billFilterParams, encode } from '../shared/queryState';
import type * as Contracts from '../shared/contracts/api';

export type SearchResponse = Contracts.SearchResponse;

export type SearchParams = {
    query: string;
    types: string[];
    limit: number;
    filters?: BillFilters;
};

export function fetchSearch(params: SearchParams): Promise<SearchResponse> {
    const queryParams = encode({
        q: params.query, types: params.types.join(','), limit: params.limit,
        ...billFilterParams(params.filters ?? {}),
    });
    return apiGet<SearchResponse>(`/api/v1/search?${queryParams.toString()}`);
}
