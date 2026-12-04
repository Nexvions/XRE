def build_inventory(files):
    inventory=[]
    for items in files:       
     file_info = {
    "name": items["name"],
    "type": items["type"],
    "size": items["size"],
    "path": items["path"]
}
    inventory.append(file_info)
    return inventory