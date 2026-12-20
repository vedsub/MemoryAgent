"""Optional helper to provision a Vertex AI Memory Bank (Agent Engine).

Only needed if you switch from OpenAI + SQLite to MEMORY_BACKEND=vertex.
Requires GOOGLE_CLOUD_PROJECT and GOOGLE_CLOUD_LOCATION environment variables
and the `vertexai` package installed.
"""

import os


def main() -> None:
    import vertexai

    project = os.environ["GOOGLE_CLOUD_PROJECT"]
    location = os.environ["GOOGLE_CLOUD_LOCATION"]

    client = vertexai.Client(project=project, location=location)
    agent_engine = client.agent_engines.create()
    resource_name = agent_engine.api_resource.name
    agent_engine_id = resource_name.rsplit("/", 1)[-1]
    print(f"Created Agent Engine: {resource_name}")
    print(f"Set AGENT_ENGINE_ID={agent_engine_id}")


if __name__ == "__main__":
    main()
