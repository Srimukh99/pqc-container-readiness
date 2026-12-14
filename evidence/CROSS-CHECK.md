# Two independent readings of every TLS 1.3 handshake

For every probe in every loop-3 result file (C0 waves 1-5, C2, holdout, controls), the group decoded from the packet capture (tshark: the ServerHello key_share) is compared with the group OpenSSL's own client reports in its log ("Negotiated TLS1.3 group: ..." for hybrid and post-quantum groups, "Peer Temp Key: ..." for classical ones). Script: `analysis/cross_check.py`; output: `CROSS-CHECK.json`.

| Verdict | Probes |
|---|---|
| Both readings agree | 796 |
| Disagree | **0** |
| No group either way (refused, no TLS, timeout) | 667 |
| TLS 1.2 probe T12 (no key share in a TLS 1.2 ServerHello; out of scope) | 101 |

Every completed TLS 1.3 handshake in the dataset is confirmed by two independent readings.
