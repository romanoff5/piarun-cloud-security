"""PCI-10A.09 network exposure and isolation rules for the offline assessment engine."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass

from piarun.model import CheckedItem, Evidence, Gap, GapStatus, Inventory, Level, Outcome, Place, Resource, RuleText
from piarun.rules.kubernetes import network_ingress, network_policies, network_services
from piarun.rules.kubernetes.label_evidence import UncoveredLabels
from piarun.rules.kubernetes.network_evidence import INGRESS, POD, POLICY, SERVICE, name_of
from piarun.rules.kubernetes.network_profile import NetworkProfile
from piarun.rules.kubernetes.workload_evidence import ABSENT, Decision, Unobserved, inapplicable, unknown


_DOCS = 'https://v1-37.docs.kubernetes.io/docs/concepts/services-networking/'
_SVC = _DOCS + 'service/'
_INGRESS = _DOCS + 'ingress/'
_POLICY = _DOCS + 'network-policies/'
_EXTERNAL_IPS = 'https://kubernetes.io/blog/2026/05/14/kubernetes-v1-36-deprecation-and-removal-of-service-externalips/'


@dataclass(frozen=True, slots=True)
class _Control:
    id: str
    text: RuleText
    level: Level
    kind: str
    evaluate: Callable[[Resource, Inventory, NetworkProfile], Decision]


@dataclass(frozen=True, slots=True)
class NetworkRule:
    control: _Control
    profile: NetworkProfile

    @property
    def id(self) -> str:
        return self.control.id

    @property
    def text(self) -> RuleText:
        return self.control.text

    @property
    def level(self) -> Level:
        return self.control.level

    @property
    def kinds(self) -> tuple[str, ...]:
        return (self.control.kind,)

    @property
    def service(self) -> str:
        return 'workloads' if self.control.kind == POD else 'network'

    def decide(self, subject: Resource | Place, inventory: Inventory) -> Iterator[CheckedItem | Gap]:
        if not isinstance(subject, Resource):
            return
        outcome = self._evaluate(subject, inventory)
        values = {'profile': self.profile.revision, 'uid': subject.properties.get('uid', ABSENT),
                  'apiVersion': subject.properties.get('apiVersion', ABSENT), **outcome.values}
        yield CheckedItem(subject.ref, outcome.outcome, Evidence(values, f'Kubernetes projection:{subject.ref.kind}'))
        if outcome.outcome is Outcome.INSECURE and outcome.values.get('unresolved'):
            yield Gap(subject.ref.place, GapStatus.PARTIAL, 'IncompleteNetworkEvidence', '.'.join(subject.ref.names))

    def _evaluate(self, resource: Resource, inventory: Inventory) -> Decision:
        try:
            namespace = name_of(resource).namespace
            if namespace in self.profile.excluded_namespaces:
                return inapplicable('NamespaceOutsideNetworkProfile', namespace=namespace)
            return self.control.evaluate(resource, inventory, self.profile)
        except UncoveredLabels as error:
            return unknown(str(error), uncoveredLabelKeys=error.keys)
        except Unobserved as error:
            return unknown(str(error))


_CONTROLS = (
    _Control('KSPM-NET-01', RuleText('Direct Service exposure declaration',
             'A NodePort or load balancer can expose a workload outside its expected network boundary.',
             'Remove unnecessary exposure mechanisms or obtain approval for the required configuration.', (_SVC,)),
             Level.WARNING, SERVICE, lambda subject, _, p: network_services.direct_exposure(subject, p.services)),
    _Control('KSPM-NET-02', RuleText('Ingress route TLS declaration',
             'An HTTP route without a matching TLS declaration may accept unprotected client traffic.',
             'Declare a matching TLS host and approved certificate reference for the route.', (_INGRESS,)),
             Level.WARNING, INGRESS, lambda subject, _, p: network_ingress.ingress_tls(subject, p.ingress)),
    _Control('KSPM-NET-03', RuleText('Pod ingress isolation selection',
             'A Pod without ingress policy selection can accept traffic outside intended boundaries.',
             'Select the Pod with an ingress NetworkPolicy and review its allowed sources and ports.', (_POLICY,)),
             Level.WARNING, POD, lambda subject, inv, p: network_policies.pod_isolation(subject, inv, p.policies, 'Ingress')),
    _Control('KSPM-NET-04', RuleText('Broad NetworkPolicy traffic declaration',
             'Broad peer or port rules can allow unintended traffic even when a Pod is selected for isolation.',
             'Limit the rule to the required peers, address ranges, protocols and ports.', (_POLICY,)),
             Level.WARNING, POLICY, lambda subject, inv, p: network_policies.broad_rules(subject, inv, p.policies)),
    _Control('KSPM-NET-05', RuleText('Pod egress isolation selection',
             'A Pod without egress policy selection can connect beyond intended boundaries.',
             'Select the Pod with an egress NetworkPolicy and review its allowed destinations and ports.', (_POLICY,)),
             Level.WARNING, POD, lambda subject, inv, p: network_policies.pod_isolation(subject, inv, p.policies, 'Egress')),
    _Control('KSPM-NET-06', RuleText('Service external IP declaration',
             'An unapproved external IP can direct Service traffic outside the intended address assignment.',
             'Remove unapproved externalIPs and use an approved exposure mechanism.', (_SVC, _EXTERNAL_IPS)),
             Level.WARNING, SERVICE, lambda subject, inv, p: network_services.external_addresses(subject, inv, p.services)),
    _Control('KSPM-NET-07', RuleText('Load balancer source-range declaration',
             'Missing or broad source ranges can allow client traffic beyond the approved networks.',
             'Declare source ranges inside the approved networks for the verified load balancer class.', (_SVC,)),
             Level.WARNING, SERVICE, lambda subject, _, p: network_services.source_ranges(subject, p.services)),
)


def network_rules(profile: NetworkProfile) -> tuple[NetworkRule, ...]:
    """Return the seven approved network rules for the shared engine."""
    return tuple(NetworkRule(control, profile) for control in _CONTROLS)
