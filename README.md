# Enterprise Hierarchical BGP Route Reflector Backbone (GTSM, MD5 & Policy Communities)

![Architecture](https://img.shields.io/badge/Architecture-Two--Tier%20Hierarchical%20BGP%20RR%20(RFC%204456)-0284c7?style=flat-square)
![Security](https://img.shields.io/badge/Control--Plane%20Security-GTSM%20(RFC%205082)%20%2B%20TCP--MD5-0ea5e9?style=flat-square)
![Traffic Engineering](https://img.shields.io/badge/Policy-BGP%20Communities%20%2B%20AS--Path%20Regex-6366f1?style=flat-square)
![Multi-Vendor](https://img.shields.io/badge/Multi--Vendor-Cisco%20IOS%20%7C%20Huawei%20VRP-f97316?style=flat-square)
![Automation](https://img.shields.io/badge/Automation-Python%20Zero--Touch%20API-22c55e?style=flat-square)

---

## 1. Executive Business Case & Architectural Overview

Large multi-region enterprise WANs and carrier backbones must scale IBGP prefix distribution without $O(N^2)$ full-mesh peering, protect external BGP control-plane sessions against remote CPU exhaustion / TCP spoofing attacks, and enforce granular service-level routing policies across autonomous systems without hardcoding brittle IP prefix ACLs on every border router.

This project designs, automates, and validates an **8-node Hierarchical BGP Backbone (`AS 65100`)** interconnecting **Headquarters (`AS 65003`)**, **Branch 1 (`AS 65001`)**, and **Branch 2 (`AS 65002`)**:

- **Two-Tier Hierarchical Route Reflection (`L1 RR` + Redundant `L2 RR` Cluster):**
  - `R3` operates as the **Level-1 Top-Tier Route Reflector**, serving `R2` and `R4`.
  - `R2` and `R4` form a **redundant Level-2 Route Reflector Cluster (`cluster-id 24.24.24.24`)**, serving edge border routers `R1` and `R5` via IBGP Peer Groups over an **OSPF Area 0** loopback underlay.
- **Hardened EBGP Peering via GTSM (RFC 5082) + TCP-MD5 (`Huawei@123`):**
  - All external BGP sessions (`S5 ↔ R3`, `S1 ↔ R1`, `S2 ↔ R5`) enforce **Generalized TTL Security Mechanism (`ttl-security hops 1` / `valid-ttl-hops 255`)**, dropping any spoofed BGP packet arriving with $\text{IP TTL} < 254$ in hardware before TCP/MD5 processing, paired with **RFC 2385 TCP-MD5 authentication**.
- **Scalable Service Segmentation via BGP Communities & AS-Path Regex:**
  - Each site originates both an **Office Automation (`OA`)** prefix (`10.0.x.1/32`, tagged at ingress/egress with community `6500x:1`) and a **Financial (`Finance`)** prefix (`10.1.x.1/32`, untagged).
  - Border policy (`FINANCE_FILTER` combining Community Lists + AS-Path regex `_65001$` / `_65002$`) allows **HQ (`S5`)** full reachability to all OA and Finance networks, allows **Branch 1 ↔ Branch 2 OA communication**, and **strictly blocks inter-branch Finance routes** (`10.1.1.1/32` ↔ `10.1.2.1/32`).

---

## 2. Network Topology (GNS3 Production Design)

![Enterprise Hierarchical BGP Route Reflector Backbone](docs/topology.png)

---

## 3. Control-Plane Hierarchy & Policy Mechanics

### 3.1 Hierarchical Route Reflection & Policy Enforcement Flow

```mermaid
flowchart TD
    subgraph HQ["Headquarters (AS 65003)"]
        S5["S5<br/>OA: 10.0.3.1/32 (65003:1)<br/>Fin: 10.1.3.1/32"]
    end

    subgraph Core["Backbone AS 65100 (OSPF Area 0 Underlay)"]
        R3["R3 — Level-1 RR"]
        R2["R2 — Level-2 RR<br/>Cluster 24.24.24.24"]
        R4["R4 — Level-2 RR<br/>Cluster 24.24.24.24"]
        R1["R1 — Border Client<br/>FINANCE_FILTER Out"]
        R5["R5 — Border Client<br/>FINANCE_FILTER Out"]

        R3 <-->|"IBGP L1-L2"| R2
        R3 <-->|"IBGP L1-L2"| R4
        R2 <-->|"Shared Cluster"| R4
        R2 <-->|"IBGP Client"| R1
        R2 <-->|"IBGP Client"| R5
        R4 <-->|"IBGP Client"| R1
        R4 <-->|"IBGP Client"| R5
    end

    subgraph B1["Branch 1 (AS 65001)"]
        S1["S1<br/>OA: 10.0.1.1/32 (65001:1)<br/>Fin: 10.1.1.1/32"]
    end

    subgraph B2["Branch 2 (AS 65002)"]
        S2["S2<br/>OA: 10.0.2.1/32 (65002:1)<br/>Fin: 10.1.2.1/32"]
    end

    S5 <-->|"EBGP GTSM + MD5"| R3
    R1 <-->|"EBGP GTSM + MD5"| S1
    R5 <-->|"EBGP GTSM + MD5"| S2
```

### 3.2 Inter-Site Reachability & Policy Matrix

| Source Site / Subnet | HQ OA (`10.0.3.1`) | HQ Finance (`10.1.3.1`) | Branch 1 OA (`10.0.1.1`) | Branch 1 Finance (`10.1.1.1`) | Branch 2 OA (`10.0.2.1`) | Branch 2 Finance (`10.1.2.1`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **HQ (`S5`, AS 65003)** | Local | Local | **Allowed** | **Allowed** | **Allowed** | **Allowed** |
| **Branch 1 (`S1`, AS 65001)** | **Allowed** | **Allowed** | Local | Local | **Allowed** *(Match `65002:1`)* | **Blocked** *(Deny `_65002$`)* |
| **Branch 2 (`S2`, AS 65002)** | **Allowed** | **Allowed** | **Allowed** *(Match `65001:1`)* | **Blocked** *(Deny `_65001$`)* | Local | Local |

---

## 4. Multi-Vendor Implementation Reference (Cisco IOS ↔ Huawei VRP)

Full configurations for all 8 devices are provided in [`configs/cisco-ios/`](configs/cisco-ios/) and [`configs/huawei-vrp/`](configs/huawei-vrp/).

| BGP Feature | Cisco IOS (`15.x`) | Huawei VRP (`AR / S-Series`) |
| :--- | :--- | :--- |
| **Community Format (`AA:NN`)** | `ip bgp-community new-format` | Default in VRP (`AA:NN`) |
| **EBGP GTSM (TTL Security)** | `neighbor 10.0.11.1 ttl-security hops 1` *(expects TTL $\ge 254$)* | `peer 10.0.11.1 valid-ttl-hops 1` *(expects TTL $\ge 255$)* |
| **TCP-MD5 Authentication** | `neighbor 10.0.11.1 password Huawei@123` | `peer 10.0.11.1 password cipher Huawei@123` |
| **IBGP Peer Group** | `neighbor IBGP peer-group`<br>`neighbor 10.10.10.2 peer-group IBGP` | `group IBGP internal`<br>`peer 10.10.10.2 group IBGP` |
| **Shared L2 RR Cluster ID** | `bgp cluster-id 24.24.24.24` | `reflector cluster-id 24.24.24.24` |
| **AS-Path Regex Filter** | `ip as-path access-list 1 permit _65002$` | `ip as-path-filter 1 permit _65002$` |

---

## 5. Repository Structure & Zero-Touch Automation

```text
enterprise-bgp-hierarchical-rr-backbone/
├── README.md
├── docs/
│   ├── topology.png                        # High-DPI rendered GNS3 architecture diagram
│   └── topology.svg                        # Scalable vector topology source
├── topology/
│   └── enterprise_bgp_hierarchical_rr.gns3 # Portable GNS3 project file
├── configs/
│   ├── cisco-ios/                          # Production Cisco IOS configs (R1-R5, S1, S2, S5)
│   └── huawei-vrp/                         # Equivalent Huawei VRP configs (R1-R5, S1, S2, S5)
└── automation/
    ├── deploy_topology.py                  # Automated GNS3 REST API topology builder
    ├── push_configs.py                     # Automated Telnet control-plane provisioning
    ├── verify_network.py                   # Automated RR, GTSM, Community & isolation checks
    └── requirements.txt
```

---

## 6. Key Engineering Takeaways

1. **Cluster-ID Loop Prevention on Redundant L2 RRs (`24.24.24.24`):** Assigning the identical `cluster-id` to both `R2` and `R4` prevents redundant L2 reflectors from accepting and re-reflecting each other's reflected updates (`CLUSTER_LIST` check), cutting control-plane memory consumption in half while preserving active-active redundancy for `R1` and `R5`.
2. **Community-First, AS-Path-Second Policy Ordering:** On `R1` (`FINANCE_FILTER`), `seq 10` explicitly **permits** routes carrying community `65002:1` (`S2` OA), `seq 20` **denies** all remaining routes originated by AS `65002` (`_65002$`, blocking `S2` Finance `10.1.2.1/32` plus any future untagged AS 65002 prefixes automatically), and `seq 100` permits HQ AS `65003` prefixes.
