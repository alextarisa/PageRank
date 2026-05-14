import os
import re
import json
import networkx as nx



def build_vault_graph(vault_path):
    graph_data = {}
    
    # Match all Obsidian [[WikiLinks]]
    link_pattern = re.compile(r'\[\[(.*?)\]\]')
    
    for root, dirs, files in os.walk(vault_path):
        for file in files:
            if file.endswith('.md'):
                note_name = file[:-3] # Remove .md extension
                file_path = os.path.join(root, file)
                
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Find all linked notes
                    raw_links = link_pattern.findall(content)
                    links = []
                    for link in raw_links:
                        clean_link = link.split('|')[0].strip() # Remove alias text
                        clean_link = clean_link.split('#')[0].strip() # Remove heading links
                        if clean_link:
                            links.append(clean_link)
                            
                    graph_data[note_name] = list(set(links))
                except Exception as e:
                    print(f"Skipping {file}: {e}")
                    
    return graph_data

# Use your actual vault folder path here
VAULT_PATH = "C:/Users/AlexTarisa/Downloads/sweet-setup-obsidian-starter-vault/PKM_LM" 
vault_links = build_vault_graph(VAULT_PATH)
print(vault_links)