from langgraph.graph import StateGraph, START, END
from typing import TypedDict
from chains import Chain
from portfolio import Portfolio
import re


class EmailState(TypedDict):


    job_url: str
    manual_description: str
    company_name: str
    page_data: str

   
    job: dict

    
    retrieved_projects: list

    
    email: str

    
    evaluation: dict
    feedback: list
    
    approved: bool
    retry_count: int
    


from langchain_community.document_loaders import WebBaseLoader
from utils import clean_text


def scrape_job_posting(state: EmailState):
    manual_description = state.get("manual_description", "")

    if manual_description.strip():
        cleaned_data = clean_text(manual_description)
    else:
        url = state["job_url"]

        try:
            loader = WebBaseLoader([url])
            docs = loader.load()

            if not docs or not docs[0].page_content.strip():
                raise ValueError("No webpage content found.")

            cleaned_data = clean_text(docs[0].page_content)

            if len(cleaned_data) < 500:
                raise ValueError("Insufficient job posting content.")

        except Exception as e:
            raise ValueError(
                f"Unable to scrape this job posting. Please paste the job description manually. Details: {e}"
            )

    return {
        "page_data": cleaned_data
    }

def extract_job_details(state: EmailState):
    chain = Chain()
    jobs = chain.extract_jobs(state["page_data"])

    if not jobs:
        raise ValueError("No job details could be extracted.")

    job = jobs[0]

    if not job.get("role") or not job.get("description"):
        raise ValueError("Invalid job posting: role or description is missing.")

    if not job.get("skills"):
        raise ValueError("Invalid job posting: no skills were extracted.")

    return {
        "job": job
    }

def retrieve_portfolio_projects(state: EmailState):

    company_name = state["company_name"]

    company_id = re.sub(
        r"[^a-z0-9_]",
        "_",
        company_name.lower().strip()
    ).strip("_")

    file_path = f"company_portfolios/{company_id}.csv"

    portfolio = Portfolio(file_path, company_name)

    results = portfolio.query_links(state["job"])

    return {
        "retrieved_projects": results["projects"]
    }

def generate_email(state: EmailState):

    chain = Chain()

    email = chain.write_mail(
        state["job"],
        state["retrieved_projects"],
        state["company_name"],
        state["feedback"]
    )

    return {
        "email": email
    }

def evaluate_generated_email(state: EmailState):

    chain = Chain()

    evaluation = chain.evaluate_email(
        state["job"],
        state["retrieved_projects"],
        state["email"],
        state["company_name"],
    )

    keys = ["relevance", "personalization", "factual_accuracy",
            "conciseness", "professional_tone"]
    
    evaluation["total_score"] = sum(int(evaluation.get(k, 0)) for k in keys)

    approved = (evaluation["total_score"] >= 35
                and int(evaluation.get("factual_accuracy", 0)) >= 8)

    return {
        "evaluation": evaluation,
        "feedback": evaluation.get("suggestions", []),
        "approved": approved,
        "retry_count": state["retry_count"] + 1
    }

def route_after_evaluation(state: EmailState):

    if state["approved"]:
        return "end"

    if state["retry_count"] >= 3:
        return "end"

    return "generate"


def build_workflow():

    graph = StateGraph(EmailState)

    graph.add_node("scrape", scrape_job_posting)
    graph.add_node("extract", extract_job_details)
    graph.add_node("retrieve", retrieve_portfolio_projects)
    graph.add_node("generate_email", generate_email)
    graph.add_node("evaluate", evaluate_generated_email)

    graph.add_edge(START, "scrape")
    graph.add_edge("scrape", "extract")
    graph.add_edge("extract", "retrieve")
    graph.add_edge("retrieve", "generate_email")
    graph.add_edge("generate_email", "evaluate")

    graph.add_conditional_edges(
        "evaluate",
        route_after_evaluation,
        {
            "generate": "generate_email",
            "end": END
        }
    )

    return graph.compile()

def run_workflow(job_url, manual_description="", company_name=""):

    app = build_workflow()

    initial_state = {
        "job_url": job_url,
        "manual_description": manual_description,
        "company_name": company_name,
        "page_data": "",
        "job": {},
        "retrieved_projects": [],
        "email": "",
        "evaluation": {},
        "feedback":[],
        "approved": False,
        "retry_count": 0
    }

    result = app.invoke(initial_state)

    return result