
import pandas as pd
import chromadb
import uuid
import re


class Portfolio:

    def __init__(self, file_path, company_name):

        self.data = pd.read_csv(file_path)

        self.data.columns = (
            self.data.columns.str.strip().str.lower()
        )

        column_mapping = {
            "project": [
                "project",
                "project name",
                "project_name",
                "name"
            ],
            "techstack": [
                "techstack",
                "tech stack",
                "tech_stack",
                "skills",
                "technologies"
            ],
            "description": [
                "description",
                "project description",
                "project_description",
                "overview"
            ],
            "problem_solved": [
                "problem_solved",
                "problem solved",
                "problem",
                "problem_statement"
            ],
            "domain": [
                "domain",
                "industry"
            ],
            "links": [
                "links",
                "link",
                "github",
                "github_link"
            ]
        }

        for standard_name, possible_names in column_mapping.items():
            for column in possible_names:
                if column in self.data.columns:
                    self.data.rename(
                        columns={column: standard_name},
                        inplace=True
                    )
                    break

        if "project" not in self.data.columns:
            raise ValueError(
                "CSV must contain a Project or Project Name column."
            )

        optional_columns = [
            "techstack",
            "description",
            "problem_solved",
            "domain",
            "links"
        ]

        for column in optional_columns:
            if column not in self.data.columns:
                self.data[column] = ""

        self.data = self.data.fillna("")

        self.data["project"] = self.data["project"].astype(str).str.strip()

        self.data = self.data[
            self.data["project"] != ""
        ]

        if self.data.empty:
            raise ValueError(
                "CSV must contain at least one valid project name."
            )

        detail_columns = [
            "techstack",
            "description",
            "problem_solved",
            "domain",
            "links"
        ]

        has_project_details = self.data[detail_columns].apply(
            lambda column: column.astype(str).str.strip().ne("")
        ).any().any()

        if not has_project_details:
            raise ValueError(
                "Add project details such as technologies, "
                "description, problem solved, or project links."
            )

        self.chroma_client = chromadb.PersistentClient(
            path="vectorstore"
        )

        company_id = re.sub(
            r"[^a-z0-9_]",
            "_",
            company_name.lower().strip()
        ).strip("_")

        if not company_id:
            raise ValueError("Invalid company name.")

        self.collection = self.chroma_client.get_or_create_collection(
            name=f"portfolio_{company_id}"
        )

    def load_portfolio(self):

        new_ids = []

        for _, row in self.data.iterrows():

            document = f"""
            Project: {row['project']}
            Technologies: {row['techstack']}
            Description: {row['description']}
            Problem Solved: {row['problem_solved']}
            Domain: {row['domain']}
            """

            project_id = str(
                uuid.uuid5(
                    uuid.NAMESPACE_DNS,
                    f"{self.collection.name}_{row['project']}"
                )
            )
            new_ids.append(project_id)

            self.collection.upsert(
                ids=[project_id],
                documents=[document],
                metadatas=[{
                    "project": str(row["project"]),
                    "techstack": str(row["techstack"]),
                    "description": str(row["description"]),
                    "problem_solved": str(row["problem_solved"]),
                    "domain": str(row["domain"]),
                    "links": str(row["links"])
                }]
            )

        # Delete projects that are no longer in the CSV
        old_ids = set(self.collection.get()["ids"]) - set(new_ids)
        if old_ids:
            self.collection.delete(ids=list(old_ids))

    def query_links(self, job):

        skills = job.get("skills", [])

        if isinstance(skills, str):
            skills = [skills]

        query = f"""
        Role: {job.get('role', '')}
        Experience: {job.get('experience', '')}
        Skills: {', '.join(skills)}
        Description: {job.get('description', '')}
        """

        results = self.collection.query(
            query_texts=[query],
            n_results=min(3, self.collection.count())
        )

        return {
            "documents": results["documents"][0],
            "projects": results["metadatas"][0],
            "distances": results["distances"][0]
        }

    def calculate_match_score(self, job):

        required_skills = set(
            skill.strip().lower()
            for skill in job.get("skills", [])
        )

        portfolio_skills = set()

        for techstack in self.data["techstack"]:
            skills = str(techstack).split(",")

            for skill in skills:
                portfolio_skills.add(skill.strip().lower())

        matched_skills = required_skills.intersection(
            portfolio_skills
        )

        if not required_skills:
            return 0

        score = (
            len(matched_skills) / len(required_skills)
        ) * 100

        return round(score, 2)
