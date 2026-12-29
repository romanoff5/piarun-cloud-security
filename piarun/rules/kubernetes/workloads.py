"""PCI-10A.07 workload and image rules for explicit offline assessment profiles."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from piarun.model import Level, RuleText
from piarun.rules.kubernetes import budgets, confinement, images, isolation
from piarun.rules.kubernetes.workload_evidence import Decision, Observation
from piarun.rules.kubernetes.workload_profile import WorkloadProfile
from piarun.rules.kubernetes.workload_rule import BOTH, CONTAINER, POD, WorkloadRule


_PSS = 'https://kubernetes.io/docs/concepts/security/pod-security-standards/'
_CONTEXT = 'https://kubernetes.io/docs/tasks/configure-pod-container/security-context/'
_IMAGES = 'https://kubernetes.io/docs/concepts/containers/images/'
_RESOURCES = 'https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/'
_CHECKLIST = 'https://kubernetes.io/docs/concepts/security/security-checklist/'


@dataclass(frozen=True, slots=True)
class _Control:
    id: str
    title: str
    rationale: str
    remediation: str
    check: Callable[[Observation], Decision]
    scopes: tuple[str, str | None] = (CONTAINER, 'linux')
    references: tuple[str, ...] = (_PSS,)
    level: Level = Level.WARNING


_CONTROLS = (
    _Control('WI-01', 'Host namespace sharing', 'Sharing host namespaces weakens workload isolation.',
             'Disable host network, PID and IPC sharing for the workload.', isolation.host_namespaces, (POD, None),
             level=Level.DANGER),
    _Control('WI-02', 'Non-root user declaration', 'A root process has broad authority inside the container.',
             'Set runAsNonRoot and remove any effective root UID override.', isolation.non_root),
    _Control('WI-03', 'Privileged Linux container', 'Privileged mode bypasses multiple container isolation controls.',
             'Remove privileged mode from the container security context.', isolation.privileged, level=Level.DANGER),
    _Control('WI-04', 'Windows HostProcess declaration', 'HostProcess can run workloads directly in host context.',
             'Disable HostProcess in the Pod and container Windows options.', isolation.host_process, (BOTH, 'windows'),
             level=Level.DANGER),
    _Control('WI-05', 'Direct hostPath volume', 'A direct host volume can expose files and device interfaces.',
             'Remove the hostPath declaration and use an approved volume source.', isolation.host_paths, (POD, None),
             level=Level.DANGER),
    _Control('WI-06', 'Unapproved host port', 'Host port declarations can expose a workload on the node network.',
             'Remove the host port or use a protocol and port approved by the profile.', isolation.host_ports,
             (CONTAINER, None)),
    _Control('WI-07', 'Privilege escalation declaration', 'A container process can acquire additional privileges.',
             'Require allowPrivilegeEscalation false and remove settings that override it.', isolation.escalation,
             references=(_PSS, _CONTEXT)),
    _Control('WI-08', 'Linux capability declaration', 'Additional capabilities can grant sensitive kernel operations.',
             'Drop all default capabilities and add only capabilities approved by the profile.', isolation.capabilities),
    _Control('WI-09', 'Seccomp profile declaration', 'A seccomp profile can reduce the available kernel system calls.',
             'Select RuntimeDefault or an approved local profile.', confinement.seccomp),
    _Control('WI-10', 'AppArmor profile declaration', 'AppArmor can restrict access to host and workload resources.',
             'Set an approved structured AppArmor profile at Pod or container scope.', confinement.apparmor),
    _Control('WI-11', 'Writable container root filesystem', 'Writing the root filesystem can help persist changes.',
             'Set readOnlyRootFilesystem and use approved writable volumes where needed.', isolation.read_only_root,
             references=(_CHECKLIST, _CONTEXT)),
    _Control('WI-12', 'Primary group declaration', 'A restricted primary group reduces exposure to group-owned files.',
             'Declare a nonzero runAsGroup at Pod or container scope.', isolation.primary_group, references=(_CONTEXT,)),
    _Control('WI-13', 'Unapproved sysctl declaration', 'A sysctl setting can affect isolation or other workloads.',
             'Use only sysctl names permitted by the selected version of the policy.', confinement.sysctls, (POD, 'linux')),
    _Control('WI-14', 'Proc mount declaration', 'The default proc masks protect sensitive kernel interfaces.',
             'Request the default proc mount type.', confinement.proc_mount),
    _Control('WI-15', 'SELinux option declaration', 'Custom SELinux identities or types can weaken the intended policy.',
             'Use an approved SELinux type and omit custom user and role overrides.', confinement.selinux, (BOTH, 'linux')),
    _Control('WI-16', 'Probe or lifecycle host override', 'Explicit destinations can send kubelet traffic outside a workload.',
             'Remove host overrides from HTTP and TCP probes or lifecycle hooks.', confinement.probe_hosts,
             (CONTAINER, None)),
    _Control('WH-01', 'Image digest declaration', 'A mutable tag alone can resolve to a different artifact.',
             'Pin the reference to an approved SHA-256 digest.', images.immutable_image, (CONTAINER, None),
             (_IMAGES, _CHECKLIST)),
    _Control('WH-02', 'Image origin declaration', 'An unapproved source can introduce untrusted image artifacts.',
             'Use a registry and repository explicitly approved by the profile.', images.image_origin, (CONTAINER, None),
             (_IMAGES, _CHECKLIST)),
    _Control('WH-03', 'CPU and memory requests', 'Requests inform scheduling and reduce resource contention.',
             'Declare positive CPU and memory requests within the selected budget policy.', budgets.requests,
             (CONTAINER, None), (_RESOURCES, _CHECKLIST)),
    _Control('WH-04', 'Memory limit declaration', 'A memory limit reduces the risk of unbounded resource consumption.',
             'Declare a positive memory limit within the selected budget policy.', budgets.memory_limit,
             (CONTAINER, None), (_RESOURCES, _CHECKLIST)),
)


def workload_rules(profile: WorkloadProfile) -> tuple[WorkloadRule, ...]:
    """Return the 20 approved workload rules. No provider or registry is contacted."""
    images.validate_origins(profile)
    return tuple(_rule(control, profile) for control in _CONTROLS)


def _rule(control: _Control, profile: WorkloadProfile) -> WorkloadRule:
    text = RuleText(control.title, control.rationale, control.remediation, control.references)
    scope, os = control.scopes
    return WorkloadRule(f'KSPM-{control.id}', text, control.check, profile, scope, os, control.level)
