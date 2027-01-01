import { apiGet, apiPost } from './client';
import type * as Contracts from '../shared/contracts/api';

export type TopicTrainingStatus = Contracts.TopicTrainingStatus;
export type MemberGraphStatus = Contracts.GraphBuildStatus;
export type IngestProgressJob = Contracts.IngestProgressJob;
export type BackfillProgress = Contracts.BackfillProgress;
export type IngestProgressResponse = Contracts.IngestProgressResponse;
export type JobStatusCounts = Contracts.JobStatusCounts;
export type GovInfoCoverage = Contracts.GovInfoCoverage;
export type StagingStatus = Contracts.StagingStatus;
export type AdminIngestSnapshot = Contracts.AdminIngestSnapshot;
export type IndexStatus = Contracts.IndexStatus;
export type SystemStatusResponse = Contracts.SystemStatusResponse;
export type BackupStatusResponse = Contracts.BackupStatusResponse;
export type DataCoverageResponse = Contracts.DataCoverageResponse;
export type FieldCoverage = Contracts.FieldCoverage;
export type IndexCoverage = Contracts.IndexCoverage;
export type SourceFreshness = Contracts.SourceFreshness;
export type SourceFreshnessResponse = Contracts.SourceFreshnessResponse;

export function fetchTopicTraining(): Promise<TopicTrainingStatus> {
    return apiGet<TopicTrainingStatus>('/api/v1/admin/topic-training');
}

export function startTopicTraining(): Promise<TopicTrainingStatus> {
    return apiPost<TopicTrainingStatus>('/api/v1/admin/topic-training');
}

export function fetchMemberGraph(): Promise<MemberGraphStatus> {
    return apiGet<MemberGraphStatus>('/api/v1/admin/member-graph');
}

export function startMemberGraph(): Promise<MemberGraphStatus> {
    return apiPost<MemberGraphStatus>('/api/v1/admin/member-graph');
}

export function fetchPerspectives(): Promise<MemberGraphStatus> {
    return apiGet<MemberGraphStatus>('/api/v1/admin/perspectives');
}

export function startPerspectives(): Promise<MemberGraphStatus> {
    return apiPost<MemberGraphStatus>('/api/v1/admin/perspectives');
}

export function fetchIngestProgress(): Promise<IngestProgressResponse> {
    return apiGet<IngestProgressResponse>('/api/v1/admin/ingest-progress');
}

export function fetchAdminIngestSnapshot(): Promise<AdminIngestSnapshot> {
    return apiGet<AdminIngestSnapshot>('/api/v1/admin/ingest-snapshot');
}

export function fetchSystemStatus(): Promise<SystemStatusResponse> {
    return apiGet<SystemStatusResponse>('/api/v1/admin/system-status');
}

export function fetchDataCoverage(): Promise<DataCoverageResponse> {
    return apiGet<DataCoverageResponse>('/api/v1/admin/data-coverage');
}

export function fetchSourceFreshness(): Promise<SourceFreshnessResponse> {
    return apiGet<SourceFreshnessResponse>('/api/v1/admin/source-freshness');
}

export function fetchBackupStatus(): Promise<BackupStatusResponse> {
    return apiGet<BackupStatusResponse>('/api/v1/admin/backup-status');
}
