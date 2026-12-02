import requests
import time
import sys
import os

GNS3_URL = "http://127.0.0.1:3088/v2"
PROJECT_NAME = "HCIP_Adv_BGP_Lab2"
CUSTOM_PROJECT_PATH = r"C:\Users\User\Desktop\LABO\Advanced Routing & Switching\LAB 2 Advanced BGP Features\HCIP_Adv_BGP_Lab2"

def get_templates():
    r = requests.get(f"{GNS3_URL}/templates")
    r.raise_for_status()
    return r.json()

def create_project(name, custom_path=None):
    r = requests.get(f"{GNS3_URL}/projects")
    r.raise_for_status()
    for p in r.json():
        if p['name'] == name:
            project_id = p['project_id']
            requests.post(f"{GNS3_URL}/projects/{project_id}/open")
            l_res = requests.get(f"{GNS3_URL}/projects/{project_id}/links")
            if l_res.status_code == 200:
                for lk in l_res.json():
                    requests.delete(f"{GNS3_URL}/projects/{project_id}/links/{lk['link_id']}")
            n_res = requests.get(f"{GNS3_URL}/projects/{project_id}/nodes")
            if n_res.status_code == 200:
                for nd in n_res.json():
                    requests.delete(f"{GNS3_URL}/projects/{project_id}/nodes/{nd['node_id']}")
            d_res = requests.get(f"{GNS3_URL}/projects/{project_id}/drawings")
            if d_res.status_code == 200:
                for dw in d_res.json():
                    requests.delete(f"{GNS3_URL}/projects/{project_id}/drawings/{dw['drawing_id']}")
            return project_id

    payload = {"name": name}
    if custom_path:
        payload["path"] = custom_path.replace("\\", "/")
    r = requests.post(f"{GNS3_URL}/projects", json=payload)
    r.raise_for_status()
    project_id = r.json()['project_id']
    requests.post(f"{GNS3_URL}/projects/{project_id}/open")
    return project_id

def create_node(project_id, name, template_id, x, y):
    data = {"name": name, "x": x, "y": y}
    r = requests.post(f"{GNS3_URL}/projects/{project_id}/templates/{template_id}", json=data)
    if r.status_code == 404:
        r = requests.post(f"{GNS3_URL}/projects/{project_id}/nodes", json={"name": name, "template_id": template_id, "x": x, "y": y})
    r.raise_for_status()
    return r.json()['node_id']

def create_link(project_id, node1_id, port1, node2_id, port2):
    def parse_port(port_str):
        adapter, port = map(int, port_str.split('/'))
        return adapter, port

    a1, p1 = parse_port(port1)
    a2, p2 = parse_port(port2)

    data = {
        "nodes": [
            {"node_id": node1_id, "adapter_number": a1, "port_number": p1},
            {"node_id": node2_id, "adapter_number": a2, "port_number": p2}
        ]
    }
    r = requests.post(f"{GNS3_URL}/projects/{project_id}/links", json=data)
    r.raise_for_status()

def add_label(project_id, text, x, y, font_size=11, color="#1e293b", bg_color=None):
    padding = 6
    char_width = font_size * 0.62
    width = int(len(text) * char_width + padding * 2)
    height = int(font_size * 1.8 + padding * 2)

    bg_rect = ""
    if bg_color:
        bg_rect = f'<rect width="{width}" height="{height}" fill="{bg_color}" rx="4" ry="4" stroke="#94a3b8" stroke-width="1" />'

    svg = (
        f'<svg width="{width}" height="{height}">'
        f'{bg_rect}'
        f'<text x="{padding}" y="{int(font_size * 1.25) + padding}" '
        f'font-family="Arial, sans-serif" font-size="{font_size}" font-weight="bold" fill="{color}">'
        f'{text}'
        f'</text></svg>'
    )
    data = {
        "x": int(x),
        "y": int(y),
        "z": 1,
        "svg": svg
    }
    requests.post(f"{GNS3_URL}/projects/{project_id}/drawings", json=data)

def main():
    print(f"Connecting to GNS3 at {GNS3_URL}...")
    try:
        templates = get_templates()
    except Exception as e:
        print(f"Error: Unable to connect to GNS3 ({e}). Please ensure GNS3 is running.")
        sys.exit(1)

    # Prioritize Cisco IOU L3 Router template
    l3_template_id = None
    for t in templates:
        if t.get('template_type') == 'iou' and ('l3' in t['name'].lower() or 'router' in t['name'].lower()):
            l3_template_id = t['template_id']
            print(f"Selected IOU Router template: {t['name']}")
            break

    if not l3_template_id:
        print("Error: No IOU L3 router template found in GNS3.")
        sys.exit(1)

    print(f"Creating project '{PROJECT_NAME}'...")
    project_id = create_project(PROJECT_NAME, CUSTOM_PROJECT_PATH)
    print(f"Project ID: {project_id}")

    # Spawning 8 nodes strictly matching Huawei Figure 2-1:
    # S5 (Top), R3 (L1 RR), R2 (L2 RR Left), R4 (L2 RR Right), R1 (Backbone Left), R5 (Backbone Right), S1 (Branch 1), S2 (Branch 2)
    print("Spawning nodes matching Figure 2-1 exactly...")
    s5_id = create_node(project_id, "S5", l3_template_id, 0, -220)
    r3_id = create_node(project_id, "R3", l3_template_id, 0, -60)
    r2_id = create_node(project_id, "R2", l3_template_id, -200, 40)
    r4_id = create_node(project_id, "R4", l3_template_id, 200, 40)
    r1_id = create_node(project_id, "R1", l3_template_id, -200, 180)
    r5_id = create_node(project_id, "R5", l3_template_id, 200, 180)
    s1_id = create_node(project_id, "S1", l3_template_id, -200, 320)
    s2_id = create_node(project_id, "S2", l3_template_id, 200, 320)

    # Cabling matching Figure 2-1 interconnects:
    print("Cabling devices...")
    # 1. S5 e0/0 <-> R3 e0/0 (10.0.35.0/24 - EBGP to Headquarters)
    create_link(project_id, s5_id, "0/0", r3_id, "0/0")

    # 2. R3 e0/1 <-> R2 e0/1 (10.0.23.0/24 - Backbone OSPF Area 0)
    create_link(project_id, r3_id, "0/1", r2_id, "0/1")

    # 3. R3 e0/2 <-> R4 e0/1 (10.0.34.0/24 - Backbone OSPF Area 0)
    create_link(project_id, r3_id, "0/2", r4_id, "0/1")

    # 4. R2 e0/0 <-> R1 e0/1 (10.0.12.0/24 - Backbone OSPF Area 0)
    create_link(project_id, r2_id, "0/0", r1_id, "0/1")

    # 5. R4 e0/0 <-> R5 e0/1 (10.0.45.0/24 - Backbone OSPF Area 0)
    create_link(project_id, r4_id, "0/0", r5_id, "0/1")

    # 6. R1 e0/0 <-> S1 e0/0 (10.0.11.0/24 - EBGP to Branch 1)
    create_link(project_id, r1_id, "0/0", s1_id, "0/0")

    # 7. R5 e0/0 <-> S2 e0/0 (10.0.25.0/24 - EBGP to Branch 2)
    create_link(project_id, r5_id, "0/0", s2_id, "0/0")

    # Canvas Visual Annotations
    print("Drawing comprehensive topology labels...")

    # Main Title Banner
    add_label(project_id, "HCIP Lab 2: Advanced BGP Features (Hierarchical RRs, Communities, GTSM, AS-Path Filter)", -280, -300, font_size=15, color="#0f172a", bg_color="#e2e8f0")

    # Domain Badges
    add_label(project_id, "Headquarters (AS 65003)", -80, -260, font_size=12, color="#7c2d12", bg_color="#ffedd5")
    add_label(project_id, "Backbone AS 65100: OSPF Area 0 / Hierarchical BGP RRs", -170, 0, font_size=12, color="#1e40af", bg_color="#dbeafe")
    add_label(project_id, "Branch 1 (AS 65001)", -270, 365, font_size=12, color="#047857", bg_color="#d1fae5")
    add_label(project_id, "Branch 2 (AS 65002)", 130, 365, font_size=12, color="#047857", bg_color="#d1fae5")

    # Device & Role Badges
    add_label(project_id, "S5 (HQ): Lo0 10.0.3.1 (OA), Lo1 10.1.3.1 (Finance) [AS 65003]", 70, -220, font_size=10, color="#7c2d12", bg_color="#ffedd5")
    add_label(project_id, "R3: Lo0 10.10.10.3 [L1-RR - Receives from L2 RRs]", 70, -60, font_size=10, color="#1e40af", bg_color="#dbeafe")
    add_label(project_id, "R2: Lo0 10.10.10.2 [L2 RR - Cluster 24.24.24.24]", -390, 40, font_size=10, color="#6b21a8", bg_color="#f3e8ff")
    add_label(project_id, "R4: Lo0 10.10.10.4 [L2 RR - Cluster 24.24.24.24]", 270, 40, font_size=10, color="#6b21a8", bg_color="#f3e8ff")
    add_label(project_id, "R1: Lo0 10.10.10.1 [L2 RR Client / AS-Path Filter]", -390, 180, font_size=10, color="#1e40af", bg_color="#dbeafe")
    add_label(project_id, "R5: Lo0 10.10.10.5 [L2 RR Client / AS-Path Filter]", 270, 180, font_size=10, color="#1e40af", bg_color="#dbeafe")
    add_label(project_id, "S1 (Branch 1): Lo0 10.0.1.1 (OA 65001:1), Lo1 10.1.1.1 (Finance)", -430, 320, font_size=10, color="#047857", bg_color="#d1fae5")
    add_label(project_id, "S2 (Branch 2): Lo0 10.0.2.1 (OA 65002:2), Lo1 10.1.2.1 (Finance)", 270, 320, font_size=10, color="#047857", bg_color="#d1fae5")

    # Subnet & Interface Port Badges
    # S5 - R3 (10.0.35.0/24)
    add_label(project_id, "10.0.35.0/24 (EBGP)", 15, -140, font_size=9, color="#334155")
    add_label(project_id, "e0/0 (.5)", 15, -185, font_size=9, color="#64748b")
    add_label(project_id, "e0/0 (.3)", 15, -95, font_size=9, color="#64748b")

    # R3 - R2 (10.0.23.0/24)
    add_label(project_id, "10.0.23.0/24", -140, -20, font_size=9, color="#334155")
    add_label(project_id, "e0/1 (.3)", -45, -35, font_size=9, color="#64748b")
    add_label(project_id, "e0/1 (.2)", -155, 15, font_size=9, color="#64748b")

    # R3 - R4 (10.0.34.0/24)
    add_label(project_id, "10.0.34.0/24", 70, -20, font_size=9, color="#334155")
    add_label(project_id, "e0/2 (.3)", 45, -35, font_size=9, color="#64748b")
    add_label(project_id, "e0/1 (.4)", 155, 15, font_size=9, color="#64748b")

    # R2 - R1 (10.0.12.0/24)
    add_label(project_id, "10.0.12.0/24", -275, 110, font_size=9, color="#334155")
    add_label(project_id, "e0/0 (.2)", -185, 75, font_size=9, color="#64748b")
    add_label(project_id, "e0/1 (.1)", -185, 145, font_size=9, color="#64748b")

    # R4 - R5 (10.0.45.0/24)
    add_label(project_id, "10.0.45.0/24", 215, 110, font_size=9, color="#334155")
    add_label(project_id, "e0/0 (.4)", 185, 75, font_size=9, color="#64748b")
    add_label(project_id, "e0/1 (.5)", 185, 145, font_size=9, color="#64748b")

    # R1 - S1 (10.0.11.0/24)
    add_label(project_id, "10.0.11.0/24 (EBGP GTSM)", -295, 250, font_size=9, color="#334155")
    add_label(project_id, "e0/0 (.2)", -185, 215, font_size=9, color="#64748b")
    add_label(project_id, "e0/0 (.1)", -185, 285, font_size=9, color="#64748b")

    # R5 - S2 (10.0.25.0/24)
    add_label(project_id, "10.0.25.0/24 (EBGP GTSM)", 215, 250, font_size=9, color="#334155")
    add_label(project_id, "e0/0 (.5)", 185, 215, font_size=9, color="#64748b")
    add_label(project_id, "e0/0 (.2)", 185, 285, font_size=9, color="#64748b")

    # Start all nodes
    print("Starting all 8 virtual nodes...")
    requests.post(f"{GNS3_URL}/projects/{project_id}/nodes/start")

    print("\n[SUCCESS] Lab 2 topology successfully created, cabled, and labeled!")
    print(f"Topology is ready in project: {PROJECT_NAME}")

if __name__ == "__main__":
    main()
