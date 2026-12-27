
import os
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.exceptions import OutputParserException

load_dotenv()


class Chain:

    def __init__(self):

        # Initialize the LLM
        self.llm = ChatGroq(
            temperature=0,
            groq_api_key=os.getenv("GROQ_API_KEY"),
            model_name="openai/gpt-oss-120b"
        )

    # Extract job postings
    def extract_jobs(self, cleaned_text):

        prompt_extract = PromptTemplate.from_template(
            """
            ### SCRAPED TEXT FROM WEBSITE:
            {page_data}

            ### INSTRUCTION:
            The scraped text is from the career's page of a website.

            Your job is to extract the job postings and
            return them in JSON format containing the following keys:

            `company_name`, `role`, `experience`, `skills`, and `description`.

            If the company name is unavailable, return null.

            Only return valid JSON.
            Do not include any preamble.
            """
        )

        chain_extract = prompt_extract | self.llm

        res = chain_extract.invoke(
            input={"page_data": cleaned_text}
        )

        json_parser = JsonOutputParser()

        try:
            jobs = json_parser.parse(res.content)

        except OutputParserException:
            raise OutputParserException(
                "Context too big or unable to parse jobs."
            )

        return jobs if isinstance(jobs, list) else [jobs]


    # Generate cold email
    
    def write_mail(self, job, links, company_name,feedback=None):

        prompt_email = PromptTemplate.from_template(
            """
            You are a professional B2B business development executive
            representing {sender_company}, a company showcasing the
            projects in the provided portfolio.

            JOB DETAILS:
            {job_description}

            RETRIEVED PORTFOLIO PROJECTS:
            {portfolio_projects}

            EVALUATION FEEDBACK:
            {feedback}

            Use this feedback to improve the email.

            Follow only suggestions supported by the job details
            and retrieved portfolio projects.

            Never add unsupported technologies, project features,
            achievements, metrics or client experience.

            Ignore suggestions that require unsupported claims.


            TASK:
            Write a personalized cold email to the company
            that posted this job.

            INSTRUCTIONS:

            1. Understand the important skills and requirements
            mentioned in the job description.

            2. Select only portfolio projects relevant to those
            job requirements.

            3. Explain how each selected project demonstrates
            relevant technical capabilities.

            4. Use only technologies and project details explicitly
            available in the portfolio.

            5. Never invent project features, clients, experience,
            performance improvements or business results.

            6. Never claim production experience, scalability,
            dedicated teams or commercial deployments unless
            explicitly supported by the portfolio.

            7. Do not claim {sender_company} supports technologies that are
            absent from the retrieved portfolio.

            8. Mention the company name if it is available.
            Otherwise, use Dear Hiring Team.

            9. Connect the portfolio capabilities to the job
            requirements instead of simply listing technologies.

            10. Keep the email under 150 words.

            11. Include a subject line and a clear call to action.

            12. This is a B2B service proposal, NOT a job application.
            13. Do not use adjectives such as high-performance,
                robust, scalable or production-grade unless
                explicitly supported by the portfolio.

            14. Do not infer project features from technologies.
                For example, using FastAPI does not prove that
                a project uses microservices or asynchronous processing.

            15. Do not include placeholders such as [Your Name],
                [Phone], [Email] or invented contact details.

            16. If a job requirement is not demonstrated by the
                portfolio, do not claim that {sender_company} supports it.

            17. Mention only 2 or 3 strongly relevant projects.
            Return only the email.
            18. Do not promise business outcomes, regulatory compliance,
                security guarantees or performance improvements unless
                explicitly supported by the portfolio.

            19. Do not assume that a company's job requirements reveal
                its internal problems or business challenges.

            20. Every benefit mentioned in the email must be directly
                connected to a demonstrated portfolio capability.
            21. Follow this email structure:

                Subject: A short, relevant subject line

                Greeting: Address the company or hiring team.

                Opening: Mention the specific role and relevant requirements.

                Portfolio relevance: Explain 2 or 3 relevant projects
                and connect their technologies to the job requirements.

                Value proposition: Explain how these demonstrated
                capabilities are relevant to the company's requirements.

                Call to action: Ask for a brief discussion.

                Closing: Best regards, {sender_company} Team.

            22. Avoid unnecessary introductions and repetitive sentences.

            23. Keep the email professional, natural and conversational.
            STRICT FACTUAL ACCURACY:
             - Never say the portfolio matches the exact or full stack if any required skill is missing.
            - Listing a tool such as Git does not prove code quality, testing or database design.
            - Use only features explicitly mentioned in the retrieved portfolio project descriptions.
            - Do not infer features or industry expertise from technologies alone.
            - Do not claim a project meets a requirement unless its description shows it., CRUD operations, authentication guarantees, regulatory compliance, or banking expertise from technologies alone.
            - Do not claim that projects support banking requirements unless explicitly demonstrated.
            - Do not describe a project as secure, scalable, or production-ready without evidence.
            - When project details are limited, describe only the project name and its listed technologies.
            COMPANY NAME HANDLING:
            - If company_name is available, use it naturally in the greeting and email.
            - If company_name is null, use "Hiring Team" or another neutral greeting.
            - Never invent a company name.
            - Do not use literal placeholders such as [Company Name].
            """
        )

        chain_email = prompt_email | self.llm

        res = chain_email.invoke(input={
            "job_description": str(job),
            "portfolio_projects": str(links),
            "feedback": str(feedback or []),
            "sender_company": company_name
        })

        return res.content



    def evaluate_email(self, job, links, email,company_name):

        prompt_evaluate = PromptTemplate.from_template(
            """
            You are evaluating a B2B sales outreach email.

            BUSINESS CONTEXT:
            {sender_company} is the company represented by the portfolio.
            It contacts companies that publish developer vacancies
            to offer relevant software development services.

            JOB DETAILS:
            {job_description}

            AVAILABLE PORTFOLIO:
            {portfolio}

            GENERATED EMAIL:
            {email}

            Evaluate the email using these five criteria:

            1. Relevance (0-10):
            Does {sender_company} offer services relevant to the job?

            2. Personalization (0-10):
            Is the email specific to the target company?

            3. Factual Accuracy (0-10):
            Are all claims supported by the portfolio?

            4. Conciseness (0-10):
            Is the email short and clear?

            5. Professional Tone (0-10):
            Is the email professional?

            IMPORTANT:


            - This is NOT a candidate job application.
            - Do not penalize the email for offering software development services.
            - Penalize unsupported technologies and experience claims.
            - Penalize invented employee availability and contact details.
            - Do not reward fabricated information.
             - Give factual_accuracy 5 or less if the email claims a full skill match while skills are missing,
              or describes work the project description does not mention.

            FEEDBACK RULES:

            - Suggestions must be actionable and supported by the available information.
            - Never suggest invented client names, case studies, business outcomes,
            performance metrics or percentage improvements.
            - Never suggest claiming certifications, compliance expertise
            or financial industry experience unless explicitly supported.
            - If company-specific information is unavailable, suggest improving
            personalization using the company name and job requirements.
            - Suggest improvements that can be made using the existing portfolio.
            - Do not suggest adding technologies that are absent from the portfolio.
            - Do not require external company research or company-specific initiatives.
            - Do not suggest adding facts that are not present in the job description or portfolio.
            - Do not suggest specific meeting dates, times, time zones, calendar links, or contact details.
            - A polite and generic call-to-action is acceptable.
            - Do not suggest bullet points unless they genuinely improve readability.
            - Prioritize factual accuracy over adding more details.
            - If the email is already good, return an empty suggestions list.
            Return ONLY valid JSON in this format:

            {{
                "relevance": 0,
                "personalization": 0,
                "factual_accuracy": 0,
                "conciseness": 0,
                "professional_tone": 0,
                "total_score": 0,
                "issues": [],
                "suggestions": []
            }}
            """
        )

        chain_evaluate = prompt_evaluate | self.llm

        res = chain_evaluate.invoke(
            input={
                "job_description": str(job),
                "portfolio": str(links),
                "email": email,
                "sender_company": company_name
            }
        )

        parser = JsonOutputParser()

        return parser.parse(res.content)
