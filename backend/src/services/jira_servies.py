import requests
from requests.auth import HTTPBasicAuth

# =================== CONFIG ==================

JIRA_BASE_URL = ""
JIRA_EMAIL = ""
JIRA_API_TOKEN = ""
# PROJECT_KEY = "PGD"
# PROJECT_NAME = "Product_generator_demo"
PROJECT_LEAD_ACCOUNT_ID = ""  # from /myself API

import requests
import json
import time

auth = (JIRA_EMAIL, JIRA_API_TOKEN)
headers = {"Content-Type": "application/json"}


class JIRASERVICE:
    """Jira Service"""

    def __init__(self):
        pass

    def create_scrum_project(self, project_name: str, project_key: str):
        url = f"{JIRA_BASE_URL}/rest/api/3/project"

        payload = {
            "key": project_key,
            "name": project_name,
            "projectTypeKey": "software",
            "projectTemplateKey": "com.pyxis.greenhopper.jira:gh-scrum-template",
            "leadAccountId": PROJECT_LEAD_ACCOUNT_ID,
        }

        response = requests.post(url, auth=auth, headers=headers, json=payload)

        if response.status_code == 201:
            print("✅ Project Created:", response.json()["id"])
            print(response.json()["key"])
            return response.json()["key"], response.json()["id"]
        else:
            print("❌ Project Creation Failed")
            print(response.text)
            return None

    def create_epic(self, project_key: str, epic_data: dict):
        url = f"{JIRA_BASE_URL}/rest/api/3/issue"
        epic_name = epic_data.get("title")
        epic_description = epic_data.get("description")
        adf_description = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": epic_description}],
                }
            ],
        }
        payload = {
            "fields": {
                "project": {"key": project_key},
                "summary": epic_name,
                "issuetype": {"name": "Epic"},
                "description": adf_description,
                # "customfield_10014": epic_name,  # Epic Name
            }
        }

        response = requests.post(url, auth=auth, headers=headers, json=payload)

        if response.status_code == 201:
            epic_key = response.json()["key"]
            print("✅ Epic Created:", epic_key)
            return epic_key
        else:
            print("❌ Epic Creation Failed")
            print(response.text)
            return None

    def create_story(self, project_key, epic_key, story_data):
        url = f"{JIRA_BASE_URL}/rest/api/3/issue"

        # Unpack story fields
        summary = story_data.get("title")
        description = story_data.get("description", "")
        story_points = story_data.get("effort_estimate")
        acceptance_criteria = story_data.get("acceptance_criteria", [])

        # Build acceptance criteria text
        ac_text = ""
        if acceptance_criteria:
            ac_text = "\n\n*Acceptance Criteria:*\n" + "\n".join(
                [f"- {item}" for item in acceptance_criteria]
            )

        # Final description
        full_description = f"{description}{ac_text}"

        adf_description = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": full_description}],
                }
            ],
        }

        payload = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "description": adf_description,
                "issuetype": {"name": "Story"},
                "parent": {"key": epic_key},
            }
        }

        # Add Story Points if field exists
        if story_points is not None:
            payload["fields"]["customfield_10016"] = story_points

        response = requests.post(url, auth=auth, headers=headers, json=payload)

        if response.status_code == 201:
            story_key = response.json()["key"]
            print("   📘 Story Created:", story_key)
            return story_key
        else:
            print("❌ Story Creation Failed")
            print(response.text)
            return None

    def create_subtask(self, project_key, story_key, subtask_data):
        url = f"{JIRA_BASE_URL}/rest/api/3/issue"

        summary = subtask_data.get("title")
        description = subtask_data.get("description", "")
        effort_estimate = subtask_data.get("effort_estimate")  # e.g., "3h", "1d"
        issue_type = subtask_data.get("issue_type", "Sub-task")

        adf_description = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": description}],
                }
            ],
        }

        payload = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "description": adf_description,
                "issuetype": {"name": issue_type},
                "parent": {"key": story_key},
            }
        }

        # Add effort estimate
        if effort_estimate:
            payload["fields"]["timetracking"] = {"originalEstimate": effort_estimate}

        response = requests.post(url, auth=auth, headers=headers, json=payload)

        if response.status_code == 201:
            sub_key = response.json()["key"]
            print("      🔹 Sub-task Created:", sub_key)
            return sub_key
        else:
            print("❌ Sub-task Creation Failed")
            print(response.text)
            return None

    def jira_runner(self, jira_json: dict):
        """Jira runner"""
        _temp_story = []
        _temp_sub_task = []
        project_name = jira_json.get("project_title")
        project_key = jira_json.get("project_key")
        epic_data = jira_json.get("epic")
        stories = jira_json.get("stories")
        flag, project_data = self.create_scrum_project(project_name, project_key)
        if not flag:
            return False, "failed to create project on jira"
        epic_key = self.create_epic(project_key, epic_data)
        if not epic_key:
            return False, "Failed to create Epic for the project"
        for story in stories:
            story_key = self.create_story(project_key, epic_key, story)
            print("#######" * 10)
            print(story_key)
            print("#######" * 10)
            if not story_key:
                _temp_story.append(story.get("title"))
            for sub_task in story.get("sub_tasks"):
                sub_task_key = self.create_subtask(project_key, story_key, sub_task)
                if not sub_task_key:

                    _temp_sub_task.append(
                        {"story": story.get("title"), "sub_task": sub_task.get("title")}
                    )
        flag = True
        if _temp_story:
            print("failed to create these stories", _temp_story)
            flag = False
        if _temp_sub_task:
            print("failed to create these sub stories", _temp_sub_task)
            flag = False
        if flag:
            return (
                True,
                f"Successfully Created project on jira",
            )
        else:
            return False, "Failed to create all Task/Subtask on Jira"


# kk = JIRASERVICE()
# print(kk.jira_runner(data))
