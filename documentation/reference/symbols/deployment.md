# deployment source reference

[All source areas](README.md)

Generated from declarations; see the catalogue scope in the index.

## cdm/deployment/__init__.py

[Source](../../../cdm/deployment/__init__.py)

No declarations in this module.


## cdm/deployment/capacity.py

[Source](../../../cdm/deployment/capacity.py)

- class: [`ResourceLimits(BaseModel)`](../../../cdm/deployment/capacity.py#L18)
- field: [`ResourceLimits.memory: int \| None`](../../../cdm/deployment/capacity.py#L19)
- class: [`Resources(BaseModel)`](../../../cdm/deployment/capacity.py#L22)
- field: [`Resources.limits: ResourceLimits`](../../../cdm/deployment/capacity.py#L23)
- field: [`Resources.reservations: ResourceLimits`](../../../cdm/deployment/capacity.py#L24)
- class: [`Deployment(BaseModel)`](../../../cdm/deployment/capacity.py#L27)
- field: [`Deployment.resources: Resources`](../../../cdm/deployment/capacity.py#L28)
- class: [`MemoryDemand(BaseModel)`](../../../cdm/deployment/capacity.py#L31)
- field: [`MemoryDemand.normal: int`](../../../cdm/deployment/capacity.py#L32)
- field: [`MemoryDemand.peak: int`](../../../cdm/deployment/capacity.py#L33)
- function: [`MemoryDemand.burst(self) -> int`](../../../cdm/deployment/capacity.py#L36)
- class: [`ComposeService(BaseModel)`](../../../cdm/deployment/capacity.py#L40)
- field: [`ComposeService.profiles: list[str]`](../../../cdm/deployment/capacity.py#L41)
- field: [`ComposeService.mem_limit: int \| None`](../../../cdm/deployment/capacity.py#L42)
- field: [`ComposeService.mem_reservation: int \| None`](../../../cdm/deployment/capacity.py#L43)
- field: [`ComposeService.deploy: Deployment`](../../../cdm/deployment/capacity.py#L44)
- function: [`ComposeService.memory_limit(self) -> int \| None`](../../../cdm/deployment/capacity.py#L47)
- function: [`ComposeService.demand(self) -> MemoryDemand \| None`](../../../cdm/deployment/capacity.py#L56)
- class: [`ComposeTopology(BaseModel)`](../../../cdm/deployment/capacity.py#L65)
- field: [`ComposeTopology.name: str`](../../../cdm/deployment/capacity.py#L66)
- field: [`ComposeTopology.services: dict[ServiceName, ComposeService]`](../../../cdm/deployment/capacity.py#L67)
- class: [`DockerInfo(BaseModel)`](../../../cdm/deployment/capacity.py#L70)
- field: [`DockerInfo.memory_bytes: int`](../../../cdm/deployment/capacity.py#L71)
- class: [`ComposeLabels(BaseModel)`](../../../cdm/deployment/capacity.py#L74)
- field: [`ComposeLabels.project: str \| None`](../../../cdm/deployment/capacity.py#L75)
- field: [`ComposeLabels.service: str \| None`](../../../cdm/deployment/capacity.py#L76)
- class: [`ContainerConfig(BaseModel)`](../../../cdm/deployment/capacity.py#L79)
- field: [`ContainerConfig.labels: ComposeLabels`](../../../cdm/deployment/capacity.py#L80)
- class: [`HostConfig(BaseModel)`](../../../cdm/deployment/capacity.py#L83)
- field: [`HostConfig.memory: int`](../../../cdm/deployment/capacity.py#L84)
- class: [`RunningContainer(BaseModel)`](../../../cdm/deployment/capacity.py#L87)
- field: [`RunningContainer.name: str`](../../../cdm/deployment/capacity.py#L88)
- field: [`RunningContainer.config: ContainerConfig`](../../../cdm/deployment/capacity.py#L89)
- field: [`RunningContainer.host: HostConfig`](../../../cdm/deployment/capacity.py#L90)
- class: [`CapacityReport(BaseModel)`](../../../cdm/deployment/capacity.py#L93)
- field: [`CapacityReport.profiles: list[str]`](../../../cdm/deployment/capacity.py#L94)
- field: [`CapacityReport.docker_memory_bytes: int`](../../../cdm/deployment/capacity.py#L95)
- field: [`CapacityReport.normal_memory_bytes: int`](../../../cdm/deployment/capacity.py#L96)
- field: [`CapacityReport.largest_burst_bytes: int`](../../../cdm/deployment/capacity.py#L97)
- field: [`CapacityReport.additional_running_memory_bytes: int`](../../../cdm/deployment/capacity.py#L98)
- field: [`CapacityReport.reserve_bytes: int`](../../../cdm/deployment/capacity.py#L99)
- field: [`CapacityReport.free_disk_bytes: int`](../../../cdm/deployment/capacity.py#L100)
- field: [`CapacityReport.minimum_free_disk_bytes: int`](../../../cdm/deployment/capacity.py#L101)
- field: [`CapacityReport.unbounded_services: list[str]`](../../../cdm/deployment/capacity.py#L102)
- field: [`CapacityReport.unknown_profiles: list[str]`](../../../cdm/deployment/capacity.py#L103)
- function: [`CapacityReport.blockers(self) -> list[str]`](../../../cdm/deployment/capacity.py#L107)
- function: [`CapacityReport.admitted(self) -> bool`](../../../cdm/deployment/capacity.py#L127)
- class: [`CapacityAssessment()`](../../../cdm/deployment/capacity.py#L131)
- function: [`CapacityAssessment.__init__(self, policy: LocalCapacityPolicy) -> None`](../../../cdm/deployment/capacity.py#L132)
- function: [`CapacityAssessment.assess(self, topologies: list[ComposeTopology], running: list[RunningContainer], docker: DockerInfo, profiles: list[str], free_disk_bytes: int) -> CapacityReport`](../../../cdm/deployment/capacity.py#L135)
- field: [`CapacityAssessment.assess.selected: dict[tuple[str, ServiceName], MemoryDemand]`](../../../cdm/deployment/capacity.py#L143)
- field: [`CapacityAssessment.assess.unbounded: list[str]`](../../../cdm/deployment/capacity.py#L144)
- field: [`CapacityAssessment.assess.known_profiles: set[str]`](../../../cdm/deployment/capacity.py#L145)
- class: [`DockerCapacityProbe()`](../../../cdm/deployment/capacity.py#L186)
- function: [`DockerCapacityProbe.__init__(self, root: Path, policy: LocalCapacityPolicy) -> None`](../../../cdm/deployment/capacity.py#L187)
- function: [`DockerCapacityProbe._run(self, arguments: list[str], cwd: Path) -> str`](../../../cdm/deployment/capacity.py#L192)
- function: [`DockerCapacityProbe.inspect(self, profiles: list[str]) -> CapacityReport`](../../../cdm/deployment/capacity.py#L203)

## cdm/deployment/ollama.py

[Source](../../../cdm/deployment/ollama.py)

- class: [`ModelRequest(BaseModel)`](../../../cdm/deployment/ollama.py#L17)
- field: [`ModelRequest.model: str`](../../../cdm/deployment/ollama.py#L18)
- class: [`OllamaStartup()`](../../../cdm/deployment/ollama.py#L21)
- function: [`OllamaStartup.__init__(self, config: OllamaConfig, session: requests.Session) -> None`](../../../cdm/deployment/ollama.py#L22)
- function: [`OllamaStartup._available(self) -> bool`](../../../cdm/deployment/ollama.py#L26)
- function: [`OllamaStartup.ensure(self, *, check_only: bool=False) -> None`](../../../cdm/deployment/ollama.py#L37)
- function: [`OllamaStartup._start(self) -> None`](../../../cdm/deployment/ollama.py#L59)
