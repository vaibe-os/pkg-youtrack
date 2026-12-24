def parse(item, body):
    if type(body) != "dict" or "description" not in body or type(body["description"]) not in ("string", "NoneType"):
        return None
    project = body.get("project")
    if type(project) != "dict" or project.get("shortName") != item["project"] or body.get("idReadable") != item["id"]:
        return None
    if not text(body.get("summary")) or type(body.get("customFields")) != "list":
        return None
    states = []
    for field in body["customFields"]:
        if type(field) != "dict" or "value" not in field or not text(field.get("name")) or not text(field.get("$type")):
            return None
        kind = field["$type"]
        if kind not in ("StateIssueCustomField", "StateMachineIssueCustomField"):
            continue
        value = field["value"]
        if value == None:
            if kind == "StateIssueCustomField":
                states.append(None)
            continue
        if type(value) != "dict":
            return None
        if kind == "StateMachineIssueCustomField" and value.get("$type") != "StateBundleElement":
            continue
        if not text(value.get("name")):
            return None
        states.append(value["name"])
    return {"title": body["summary"], "description": body["description"] or "", "status": states[0] if len(states) == 1 else None}

def text(x):
    return type(x) == "string" and bool(x.strip())

def main(command, input):
    records = []
    for pos, item in enumerate(input["links"]):
        record = dict(item)
        if "error" not in record:
            response = host("issue", str(pos))
            if "error" in response:
                record["error"] = response["error"]
            else:
                data = parse(item, response["data"])
                if data == None:
                    record["error"] = "invalid_response"
                elif command == "check":
                    record["fields_verified"] = True
                    record["status"] = data["status"]
                else:
                    record["data"] = data
                    record["comments"] = response.get("comments", [])
                    if not response.get("comments_verified"):
                        record["error"] = "comments_unverified: " + response.get("comments_error", "update CLI")
        records.append(record)
    return {"provider": "youtrack", "records": records}
