from agents.planner_agent import create_esg_execution_plan

plan = create_esg_execution_plan(
    has_documents=True,
    has_web_research=False,
    has_urls=False,
    include_calculations=True
)

print("\nESG PLANNER TEST")
print("----------------")

print("Workflow:", plan["workflow_name"])
print("Total tasks:", plan["total_tasks"])

for task in plan["tasks"]:
    print(
        task["task_id"],
        "|",
        task["agent"],
        "|",
        task["status"]
    )

print("\nPlanner test completed.")