# Digital audit management and working papers

ISO/IEC 27001:2022 establishes ISMS requirements. ISO 19011:2026 provides management-system auditing guidance; it is not a certification standard. Mapping a control or passing a pipeline does not establish conformity or certification. Use your licensed standards to confirm applicability, current amendments, exact requirements and the approved Statement of Applicability.

## Audit programme
Lead auditor defines objectives, scope, risk-based frequency, processes, criteria, resources and methods. Cover training, HR, finance, IT, development, procurement, facilities and management. Prioritise failed gates, privileged access, certificate integrity, supplier dependencies and overdue CAPA. Establish competence and independence; do not assign the developer as sole verifier of their own corrective action.

For remote/digital audits, agree secure evidence transfer, read-only access, screen-sharing boundaries, recording permission, confidentiality, time zones, accessibility and alternative methods if connections fail. Minimise personal data and avoid learner health/NRIC data. Confirm source, timestamp, version, authority and completeness of digital evidence. Corroborate screenshots with primary logs/configuration and interviews. An attractive dashboard is not sufficient audit evidence.

## RACI example
| Activity | Responsible | Accountable | Consulted | Informed |
|---|---|---|---|---|
| Learning/practical evidence | Trainer | Training manager | Registrar | Learner |
| Certificate approval | Registrar | Programme director | Trainer, compliance | Learner |
| Secure code and tests | Developer | IT manager | Security reviewer | Auditor |
| Merge review | Independent peer | Repository owner | Risk owner | Developer |
| Release and rollback | Operations custodian | Release owner | Independent verifier | Departments |
| Backup restoration | Operations custodian | Data owner | Security, auditor | Management |
| Retention/disposal | Records custodian | Data owner | Legal/privacy, independent approver | Auditor |
| Audit programme | Lead auditor | Management | Department owners | Audit team |
| Correction and CAPA | Department risk owner | Process owner | Developer/operations | Auditor |
| Effectiveness and closure | Independent auditor | Lead auditor | Risk owner | Management |

## Finding template
- Finding ID / source run / department / risk owner:
- Applicable criterion (standard clause/control, SoA entry, policy and version):
- Condition and primary evidence (exact record, SHA, timestamp, sample/population):
- Expected versus observed result / reproducible steps:
- Risk and business consequence:
- Classification and rationale (do not assign major/minor solely from scanner severity):
- Correction, root cause, corrective action, owner and due date:
- Independent verifier and competence:
- Fresh permitted and prohibited test cases, results and hashes:
- Residual risk and management decision:
- Closure authority, date and evidence link:

## Synthetic worked examples
| Department | Criterion / observed condition | Action and effectiveness test | Closure responsibility |
|---|---|---|---|
| Training | Internal certificate policy: practical result absent | Require attendance, score and observed practical; deny incomplete record and approve complete record | Registrar approves certificate; independent auditor verifies control |
| HR | Access review policy / A.5.18: leaver still active | Disable account; test both new and existing sessions denied | HR owner + IAM custodian, auditor retest |
| Finance | Least privilege / A.8.3: learner can request finance export | Remove route permission; test each role and ownership | Finance owner, security reviewer |
| IT | Backup policy / A.8.13: only backup success log retained | Restore into isolated DB, compare content, verify application and RPO/RTO | Operations, independent verifier |
| Development | A.8.32 change control: main accepts direct pushes | Protect branch; attempt denied push and failed-MR merge | Repo owner, independent auditor |
| Procurement | A.5.19 supplier assessment missing | Review hosting assurance, incident notification and disposal evidence | Procurement owner, compliance |
| Facilities | A.7.7 clear screen: shared workstation left unlocked | Apply session policy, observe timeout and reauthentication | Facilities owner, auditor |
| Management | 9.3/10.2: dashboard says closed without retest | Reopen decision record and require primary effectiveness evidence | Lead auditor and management |

These are synthetic scenarios. The portal seeds eight open findings; it does not claim the listed external actions have occurred.

## Management review inputs
Audit outcomes and trends; effectiveness of information-security controls; unresolved risks; incidents and corrective actions; interested-party/supplier changes; resources and competence; proposed improvements. Record decisions, owners, dates and follow-up. Automated severity and traffic-light status support prioritisation only.

## Backup/disposal approval record
Asset/data class; owner; retention basis; scope incl. replicas/snapshots; legal-hold result; backup ID/hash; key custody; last successful restore; requested action; requester; independent approver; execution identity/time; provider evidence; post-action verification; exception and residual risk. Keep destruction evidence separately from destroyed data. Retention values are organisation choices and must be reviewed for Singapore privacy, contractual and other applicable obligations.
