# Information Security Policy

## Access Control
Access to Northwind Robotics systems follows the principle of least privilege. Employees
receive only the access their role requires, granted through role-based groups in the
identity provider. Access reviews run quarterly, and managers must confirm or revoke each
report's access. Access is removed automatically on the employee's last working day.

## Authentication and Passwords
All employees must use the company single sign-on with multi-factor authentication
enabled. Passwords must be at least 14 characters and are checked against known
breached-password lists. Company laptops require full-disk encryption and an automatic
screen lock after ten minutes. Never reuse a work password on a personal account, and
never share credentials.

## Data Classification and Handling
Northwind classifies data as Public, Internal, Confidential, or Restricted. Confidential
and Restricted data must be encrypted at rest and in transit and may be shared only on a
need-to-know basis. Customer inventory data is Confidential by default. Restricted data,
such as security keys and personal data, has additional storage and access controls.

## Incident Response
Report suspected security incidents to security@northwind-robotics.com or the IT Security
Slack channel immediately. The security team triages reports within one hour during
business hours. Do not attempt to investigate or remediate on your own; preserve evidence
and follow the security team's instructions. A post-incident review follows every
confirmed incident.

## Device and Endpoint Security
All company devices are enrolled in mobile device management, which enforces encryption,
screen lock, and security updates. Personal devices may access only email and calendar,
and only through the managed app container. Lost or stolen devices must be reported to IT
Security within 24 hours so the device can be remotely wiped.
