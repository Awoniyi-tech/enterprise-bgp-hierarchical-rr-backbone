import telnetlib
import time
import requests
import sys

GNS3_URL = "http://127.0.0.1:3088/v2"
PROJECT_NAME = "HCIP_Adv_BGP_Lab2"

def get_nodes():
    r = requests.get(f"{GNS3_URL}/projects")
    r.raise_for_status()
    project_id = None
    for p in r.json():
        if p['name'] == PROJECT_NAME:
            project_id = p['project_id']
            break
    if not project_id:
        print(f"Error: Project '{PROJECT_NAME}' not found.")
        sys.exit(1)
        
    r = requests.get(f"{GNS3_URL}/projects/{project_id}/nodes")
    r.raise_for_status()
    return {n['name']: (n.get('console_host', '127.0.0.1'), n.get('console')) for n in r.json() if n.get('console')}

def run_commands_on_node(name, host, port, cmd_list):
    print(f"\n=======================================================")
    print(f"               NODE: {name} ({host}:{port})")
    print(f"=======================================================")
    try:
        tn = telnetlib.Telnet(host, port, timeout=10)
        tn.write(b"\r\n")
        time.sleep(0.5)
        tn.write(b"terminal length 0\r\n")
        time.sleep(0.5)
        
        for cmd in cmd_list:
            print(f"\n>>> Running: {cmd}")
            tn.write(cmd.encode('ascii') + b"\r\n")
            time.sleep(1.2)
            output = tn.read_very_eager().decode('ascii', errors='ignore')
            print(output.strip())
            
        tn.close()
    except Exception as e:
        print(f"[-] Error communicating with {name}: {e}")

def main():
    print(f"=== Starting Comprehensive Live Verification for {PROJECT_NAME} ===")
    node_map = get_nodes()

    # 1. Verify OSPF Underlay on Backbone (R2 and R4)
    print("\n--- 1. Checking Backbone OSPF Underlay ---")
    if "R2" in node_map:
        host, port = node_map["R2"]
        run_commands_on_node("R2", host, port, [
            "show ip ospf neighbor",
            "show ip route ospf"
        ])

    # 2. Verify Hierarchical Route Reflector on R2 and R4
    print("\n--- 2. Checking Hierarchical Route Reflector (L2 RRs: R2, R4) ---")
    if "R2" in node_map:
        host, port = node_map["R2"]
        run_commands_on_node("R2", host, port, [
            "show ip bgp summary",
            "show ip bgp 10.0.1.1"  # Check Cluster-id 24.24.24.24 and Originator ID
        ])

    # 3. Verify Level-1 RR on R3
    print("\n--- 3. Checking Level-1 Route Reflector (R3) ---")
    if "R3" in node_map:
        host, port = node_map["R3"]
        run_commands_on_node("R3", host, port, [
            "show ip bgp summary",
            "show ip bgp"
        ])

    # 4. Verify Branch 1 (S1) - Routing table, Community & Finance Isolation
    print("\n--- 4. Checking Branch 1 (S1) Routes, Communities, and Isolation ---")
    if "S1" in node_map:
        host, port = node_map["S1"]
        run_commands_on_node("S1", host, port, [
            "show ip bgp summary",
            "show ip bgp",                         # 10.0.2.1 MUST be present, 10.1.2.1 MUST be absent!
            "show ip bgp 10.0.3.1",               # Verify Community <65003:1>
            "ping 10.0.2.1 source 10.0.1.1",       # OA Branch1 -> Branch2 (MUST SUCCEED)
            "ping 10.1.3.1 source 10.1.1.1",       # Finance Branch1 -> HQ (MUST SUCCEED)
            "ping 10.1.2.1 source 10.1.1.1"        # Finance Branch1 -> Branch2 (MUST FAIL / NO ROUTE)
        ])

    # 5. Verify Branch 2 (S2) - Routing table, Community & Finance Isolation
    print("\n--- 5. Checking Branch 2 (S2) Routes, Communities, and Isolation ---")
    if "S2" in node_map:
        host, port = node_map["S2"]
        run_commands_on_node("S2", host, port, [
            "show ip bgp summary",
            "show ip bgp",                         # 10.0.1.1 MUST be present, 10.1.1.1 MUST be absent!
            "show ip bgp 10.0.3.1",               # Verify Community <65003:1>
            "ping 10.0.1.1 source 10.0.2.1",       # OA Branch2 -> Branch1 (MUST SUCCEED)
            "ping 10.1.3.1 source 10.1.2.1",       # Finance Branch2 -> HQ (MUST SUCCEED)
            "ping 10.1.1.1 source 10.1.2.1"        # Finance Branch2 -> Branch1 (MUST FAIL / NO ROUTE)
        ])

    # 6. Verify Headquarters (S5) - Full visibility to all branches
    print("\n--- 6. Checking Headquarters (S5) Full Mesh Routing ---")
    if "S5" in node_map:
        host, port = node_map["S5"]
        run_commands_on_node("S5", host, port, [
            "show ip bgp summary",
            "show ip bgp",
            "ping 10.1.1.1 source 10.1.3.1",       # HQ -> Branch1 Finance (MUST SUCCEED)
            "ping 10.1.2.1 source 10.1.3.1"        # HQ -> Branch2 Finance (MUST SUCCEED)
        ])

    print("\n=======================================================")
    print("      LIVE VERIFICATION EXECUTION COMPLETE")
    print("=======================================================")

if __name__ == "__main__":
    main()
