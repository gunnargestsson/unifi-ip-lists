# unifi-ip-lists

Plain-text IPv4 allowlists (one CIDR per line) for UniFi **Dynamic** IP lists.
A GitHub Action rebuilds them daily from the official sources and commits only when they change.

| File | Contents | Source |
| --- | --- | --- |
| [`webhooks.txt`](webhooks.txt) | All of the below, merged, plus [`extra-ipv4.txt`](extra-ipv4.txt) | — |
| [`github-hooks.txt`](github-hooks.txt) | GitHub webhook senders | `hooks` in <https://api.github.com/meta> |
| [`azure-devops.txt`](azure-devops.txt) | Azure DevOps (service hooks) | Azure service tag `AzureDevOps` |
| [`business-central.txt`](business-central.txt) | Dynamics 365 Business Central | Azure service tag `Dynamics365BusinessCentral` |

Azure service tags come from the weekly
[Azure IP Ranges and Service Tags – Public Cloud](https://www.microsoft.com/en-us/download/details.aspx?id=56519) file.

## Use in UniFi

Create a list with **Type: IPv4**, **Source: Dynamic**, and the raw URL, for example:

```text
https://raw.githubusercontent.com/gunnargestsson/unifi-ip-lists/main/webhooks.txt
```

## Adding your own entries

Edit [`extra-ipv4.txt`](extra-ipv4.txt) (one IP or CIDR per line, `#` for comments) and push.
The workflow runs on that push and merges the entries into `webhooks.txt`.

## Notes

- IPv4 only. IPv6 ranges are dropped.
- If a source fails or returns suspiciously few ranges, the run fails and the previous lists stay in place.
- Run it manually from the **Actions** tab (*Update IP lists → Run workflow*).
