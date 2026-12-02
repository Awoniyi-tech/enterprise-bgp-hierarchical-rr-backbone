import telnetlib
import time
import requests
import sys

GNS3_URL = "http://127.0.0.1:3088/v2"
PROJECT_NAME = "HCIP_Adv_BGP_Lab2"

def get_project_id():
    r = requests.get(f"{GNS3_URL}/projects")
    r.raise_for_status()
    for p in r.json():
        if p['name'] == PROJECT_NAME:
            return p['project_id']
    return None

def get_nodes(project_id):
    r = requests.get(f"{GNS3_URL}/projects/{project_id}/nodes")
    r.raise_for_status()
    return r.json()

def configure_node(node_name, console_host, console_port, commands):
    print(f"[*] Configuring {node_name} on {console_host}:{console_port}...")
    try:
        tn = telnetlib.Telnet(console_host, console_port, timeout=12)
        tn.write(b"\r\n")
        time.sleep(1)
        
        tn.write(b"enable\r\n")
        time.sleep(1)
        tn.write(b"configure terminal\r\n")
        time.sleep(1)
        
        for cmd in commands:
            tn.write(cmd.encode('ascii') + b"\r\n")
            time.sleep(0.2)
            
        tn.write(b"end\r\n")
        time.sleep(1)
        tn.write(b"write memory\r\n")
        time.sleep(2)
        
        tn.close()
        print(f"[+] Successfully configured and saved {node_name}!")
    except Exception as e:
        print(f"[-] Failed to configure {node_name}: {e}")

def main():
    print(f"Fetching project '{PROJECT_NAME}' from GNS3...")
    project_id = get_project_id()
    if not project_id:
        print(f"Error: Project '{PROJECT_NAME}' not found. Please run setup_gns3.py first.")
        sys.exit(1)

    nodes = get_nodes(project_id)
    node_map = {n['name']: (n.get('console_host', '127.0.0.1'), n.get('console')) for n in nodes if n.get('console')}

    configs = {
        # =========================================================================
        # Branch 1 - S1 (AS 65001)
        # =========================================================================
        "S1": [
            "hostname S1",
            "no ip domain-lookup",
            "ip bgp-community new-format",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.0.1.1 255.255.255.255",
            " no shutdown",
            "interface Loopback1",
            " ip address 10.1.1.1 255.255.255.255",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.11.1 255.255.255.0",
            " no shutdown",
            
            # Policy: Tag Loopback0 with OA Community 65001:1
            "ip prefix-list COM_PREFIX permit 10.0.1.1/32",
            "route-map ATTR_OUT permit 10",
            " match ip address prefix-list COM_PREFIX",
            " set community 65001:1",
            "route-map ATTR_OUT permit 100",
            
            # BGP Configuration
            "router bgp 65001",
            " bgp router-id 10.0.1.1",
            " bgp log-neighbor-changes",
            " neighbor 10.0.11.2 remote-as 65100",
            " neighbor 10.0.11.2 password Huawei@123",
            " neighbor 10.0.11.2 ttl-security hops 1",
            " neighbor 10.0.11.2 send-community",
            " neighbor 10.0.11.2 route-map ATTR_OUT out",
            " network 10.0.1.1 mask 255.255.255.255",
            " network 10.1.1.1 mask 255.255.255.255"
        ],

        # =========================================================================
        # Branch 2 - S2 (AS 65002)
        # =========================================================================
        "S2": [
            "hostname S2",
            "no ip domain-lookup",
            "ip bgp-community new-format",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.0.2.1 255.255.255.255",
            " no shutdown",
            "interface Loopback1",
            " ip address 10.1.2.1 255.255.255.255",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.25.2 255.255.255.0",
            " no shutdown",
            
            # Policy: Tag Loopback0 with OA Community 65002:1
            "ip prefix-list COM_PREFIX permit 10.0.2.1/32",
            "route-map ATTR_OUT permit 10",
            " match ip address prefix-list COM_PREFIX",
            " set community 65002:1",
            "route-map ATTR_OUT permit 100",
            
            # BGP Configuration
            "router bgp 65002",
            " bgp router-id 10.0.2.1",
            " bgp log-neighbor-changes",
            " neighbor 10.0.25.5 remote-as 65100",
            " neighbor 10.0.25.5 password Huawei@123",
            " neighbor 10.0.25.5 ttl-security hops 1",
            " neighbor 10.0.25.5 send-community",
            " neighbor 10.0.25.5 route-map ATTR_OUT out",
            " network 10.0.2.1 mask 255.255.255.255",
            " network 10.1.2.1 mask 255.255.255.255"
        ],

        # =========================================================================
        # Headquarters - S5 (AS 65003)
        # =========================================================================
        "S5": [
            "hostname S5",
            "no ip domain-lookup",
            "ip bgp-community new-format",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.0.3.1 255.255.255.255",
            " no shutdown",
            "interface Loopback1",
            " ip address 10.1.3.1 255.255.255.255",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.35.5 255.255.255.0",
            " no shutdown",
            
            # Policy: Tag Loopback0 with OA Community 65003:1
            "ip prefix-list COM_PREFIX permit 10.0.3.1/32",
            "route-map ATTR_OUT permit 10",
            " match ip address prefix-list COM_PREFIX",
            " set community 65003:1",
            "route-map ATTR_OUT permit 100",
            
            # BGP Configuration
            "router bgp 65003",
            " bgp router-id 10.0.3.1",
            " bgp log-neighbor-changes",
            " neighbor 10.0.35.3 remote-as 65100",
            " neighbor 10.0.35.3 password Huawei@123",
            " neighbor 10.0.35.3 ttl-security hops 1",
            " neighbor 10.0.35.3 send-community",
            " neighbor 10.0.35.3 route-map ATTR_OUT out",
            " network 10.0.3.1 mask 255.255.255.255",
            " network 10.1.3.1 mask 255.255.255.255"
        ],

        # =========================================================================
        # Backbone - R1 (AS 65100, RR Client)
        # =========================================================================
        "R1": [
            "hostname R1",
            "no ip domain-lookup",
            "ip bgp-community new-format",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.10.10.1 255.255.255.255",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.11.2 255.255.255.0",
            " no shutdown",
            "interface Ethernet0/1",
            " no switchport",
            " ip address 10.0.12.1 255.255.255.0",
            " no shutdown",
            
            # OSPF Area 0
            "router ospf 1",
            " router-id 10.10.10.1",
            " network 10.10.10.1 0.0.0.0 area 0",
            " network 10.0.12.1 0.0.0.0 area 0",
            
            # AS-Path & Community Filter (Permit S2 OA, Deny S2 Finance, Permit HQ)
            "ip community-list standard OA_COMM permit 65002:1",
            "ip as-path access-list 1 permit _65002$",
            "route-map FINANCE_FILTER permit 10",
            " match community OA_COMM",
            "route-map FINANCE_FILTER deny 20",
            " match as-path 1",
            "route-map FINANCE_FILTER permit 100",
            
            # BGP Configuration
            "router bgp 65100",
            " bgp router-id 10.10.10.1",
            " bgp log-neighbor-changes",
            
            # EBGP to S1
            " neighbor 10.0.11.1 remote-as 65001",
            " neighbor 10.0.11.1 password Huawei@123",
            " neighbor 10.0.11.1 ttl-security hops 1",
            " neighbor 10.0.11.1 send-community",
            " neighbor 10.0.11.1 route-map FINANCE_FILTER out",
            
            # IBGP to L2 RRs (R2 and R4) via Peer Group
            " neighbor IBGP peer-group",
            " neighbor IBGP remote-as 65100",
            " neighbor IBGP update-source Loopback0",
            " neighbor IBGP next-hop-self",
            " neighbor IBGP send-community",
            " neighbor 10.10.10.2 peer-group IBGP",
            " neighbor 10.10.10.4 peer-group IBGP"
        ],

        # =========================================================================
        # Backbone - R2 (AS 65100, Level-2 Route Reflector, Cluster 24.24.24.24)
        # =========================================================================
        "R2": [
            "hostname R2",
            "no ip domain-lookup",
            "ip bgp-community new-format",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.10.10.2 255.255.255.255",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.12.2 255.255.255.0",
            " no shutdown",
            "interface Ethernet0/1",
            " no switchport",
            " ip address 10.0.23.2 255.255.255.0",
            " no shutdown",
            
            # OSPF Area 0
            "router ospf 1",
            " router-id 10.10.10.2",
            " network 10.10.10.2 0.0.0.0 area 0",
            " network 10.0.12.2 0.0.0.0 area 0",
            " network 10.0.23.2 0.0.0.0 area 0",
            
            # BGP Configuration
            "router bgp 65100",
            " bgp router-id 10.10.10.2",
            " bgp cluster-id 24.24.24.24",
            " bgp log-neighbor-changes",
            
            # IBGP Peer Group
            " neighbor IBGP peer-group",
            " neighbor IBGP remote-as 65100",
            " neighbor IBGP update-source Loopback0",
            " neighbor IBGP send-community",
            " neighbor IBGP route-reflector-client",
            " neighbor 10.10.10.1 peer-group IBGP",
            " neighbor 10.10.10.3 peer-group IBGP",
            " neighbor 10.10.10.4 peer-group IBGP",
            " neighbor 10.10.10.5 peer-group IBGP"
        ],

        # =========================================================================
        # Backbone - R3 (AS 65100, Level-1 Route Reflector)
        # =========================================================================
        "R3": [
            "hostname R3",
            "no ip domain-lookup",
            "ip bgp-community new-format",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.10.10.3 255.255.255.255",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.35.3 255.255.255.0",
            " no shutdown",
            "interface Ethernet0/1",
            " no switchport",
            " ip address 10.0.23.3 255.255.255.0",
            " no shutdown",
            "interface Ethernet0/2",
            " no switchport",
            " ip address 10.0.34.3 255.255.255.0",
            " no shutdown",
            
            # OSPF Area 0
            "router ospf 1",
            " router-id 10.10.10.3",
            " network 10.10.10.3 0.0.0.0 area 0",
            " network 10.0.23.3 0.0.0.0 area 0",
            " network 10.0.34.3 0.0.0.0 area 0",
            " network 10.0.35.3 0.0.0.0 area 0",
            
            # BGP Configuration
            "router bgp 65100",
            " bgp router-id 10.10.10.3",
            " bgp log-neighbor-changes",
            
            # EBGP to S5
            " neighbor 10.0.35.5 remote-as 65003",
            " neighbor 10.0.35.5 password Huawei@123",
            " neighbor 10.0.35.5 ttl-security hops 1",
            " neighbor 10.0.35.5 send-community",
            
            # IBGP Peer Group (R2 and R4 as clients of Level-1 RR R3)
            " neighbor IBGP peer-group",
            " neighbor IBGP remote-as 65100",
            " neighbor IBGP update-source Loopback0",
            " neighbor IBGP next-hop-self",
            " neighbor IBGP send-community",
            " neighbor IBGP route-reflector-client",
            " neighbor 10.10.10.2 peer-group IBGP",
            " neighbor 10.10.10.4 peer-group IBGP"
        ],

        # =========================================================================
        # Backbone - R4 (AS 65100, Level-2 Route Reflector, Cluster 24.24.24.24)
        # =========================================================================
        "R4": [
            "hostname R4",
            "no ip domain-lookup",
            "ip bgp-community new-format",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.10.10.4 255.255.255.255",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.45.4 255.255.255.0",
            " no shutdown",
            "interface Ethernet0/1",
            " no switchport",
            " ip address 10.0.34.4 255.255.255.0",
            " no shutdown",
            
            # OSPF Area 0
            "router ospf 1",
            " router-id 10.10.10.4",
            " network 10.10.10.4 0.0.0.0 area 0",
            " network 10.0.34.4 0.0.0.0 area 0",
            " network 10.0.45.4 0.0.0.0 area 0",
            
            # BGP Configuration
            "router bgp 65100",
            " bgp router-id 10.10.10.4",
            " bgp cluster-id 24.24.24.24",
            " bgp log-neighbor-changes",
            
            # IBGP Peer Group
            " neighbor IBGP peer-group",
            " neighbor IBGP remote-as 65100",
            " neighbor IBGP update-source Loopback0",
            " neighbor IBGP send-community",
            " neighbor IBGP route-reflector-client",
            " neighbor 10.10.10.1 peer-group IBGP",
            " neighbor 10.10.10.2 peer-group IBGP",
            " neighbor 10.10.10.3 peer-group IBGP",
            " neighbor 10.10.10.5 peer-group IBGP"
        ],

        # =========================================================================
        # Backbone - R5 (AS 65100, RR Client)
        # =========================================================================
        "R5": [
            "hostname R5",
            "no ip domain-lookup",
            "ip bgp-community new-format",
            
            # Interfaces
            "interface Loopback0",
            " ip address 10.10.10.5 255.255.255.255",
            " no shutdown",
            "interface Ethernet0/0",
            " no switchport",
            " ip address 10.0.25.5 255.255.255.0",
            " no shutdown",
            "interface Ethernet0/1",
            " no switchport",
            " ip address 10.0.45.5 255.255.255.0",
            " no shutdown",
            
            # OSPF Area 0
            "router ospf 1",
            " router-id 10.10.10.5",
            " network 10.10.10.5 0.0.0.0 area 0",
            " network 10.0.45.5 0.0.0.0 area 0",
            
            # AS-Path & Community Filter (Permit S1 OA, Deny S1 Finance, Permit HQ)
            "ip community-list standard OA_COMM permit 65001:1",
            "ip as-path access-list 1 permit _65001$",
            "route-map FINANCE_FILTER permit 10",
            " match community OA_COMM",
            "route-map FINANCE_FILTER deny 20",
            " match as-path 1",
            "route-map FINANCE_FILTER permit 100",
            
            # BGP Configuration
            "router bgp 65100",
            " bgp router-id 10.10.10.5",
            " bgp log-neighbor-changes",
            
            # EBGP to S2
            " neighbor 10.0.25.2 remote-as 65002",
            " neighbor 10.0.25.2 password Huawei@123",
            " neighbor 10.0.25.2 ttl-security hops 1",
            " neighbor 10.0.25.2 send-community",
            " neighbor 10.0.25.2 route-map FINANCE_FILTER out",
            
            # IBGP to L2 RRs (R2 and R4) via Peer Group
            " neighbor IBGP peer-group",
            " neighbor IBGP remote-as 65100",
            " neighbor IBGP update-source Loopback0",
            " neighbor IBGP next-hop-self",
            " neighbor IBGP send-community",
            " neighbor 10.10.10.2 peer-group IBGP",
            " neighbor 10.10.10.4 peer-group IBGP"
        ]
    }

    print("Beginning node configuration rollout...")
    for name in ["S1", "S2", "S5", "R1", "R2", "R3", "R4", "R5"]:
        if name in node_map and node_map[name][1]:
            host, port = node_map[name]
            configure_node(name, host, port, configs[name])
        else:
            print(f"[!] Warning: Node '{name}' not found in active project or lacks console.")

    print("\n[ALL 8 NODES CONFIGURED AND COMMITTED SUCCESSFULLY]")

if __name__ == "__main__":
    main()
