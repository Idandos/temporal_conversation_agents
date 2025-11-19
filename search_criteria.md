# Job Search Criteria

## Profile
*   **Role:** Experienced Python Developer / Team Lead / Group Lead.
*   **Experience Level:** Senior / Lead. Was a team lead, Managed a small group of two teams (~15 people: BE, FE, QA, DS, TLs).
*   **Core Focus:** Backend Engineering (BE), Python, LLM, RAG, Agentic Architectures, Ideation to Production, Architecture, Design.
*   **Education:** BSc in Computer Science

## Technical Expertise
*   **Languages:** Python (Expert).
*   **AI/LLM:** RAG, LLM Workflows, Agentic Architectures.
*   **Lifecycle:** Ideation to Production, Architecture, Design.

## Preferences
*   **Location:** Israel (Herzliya, Tel Aviv, Kfar Saba, Netanya, or near those.
*   **Company Type:** Small companies, Startups, Relatively new. Or High paying companies.
*   **Product:** Interesting products. Cool products.
    *   **Exclude:** Traditional Cyber / Security companies (unless it's AI-specific security/agents).
*   **Management:** Open to IC (Individual Contributor) or Lead roles. Does not have to be a "big manager" role.
    *   **Target Distribution:** 25% Team Lead, 25% Group Lead, 25% IC, 25% Architect.

## Search Constraints
*   **Posting Date:** On or after August 2025.

## Documentation Standards

For each *relevant* position or prospect, create a markdown file with the following structure:
None interesting positions should be ignored.

### File Naming Convention
*   **Specific Job Postings:** `job_<company_name>_<role_slug>.md`
    *   Example: `job_zenity_senior_genai_engineer.md`
*   **General Prospects:** `prospect_<company_name>_<domain_slug>.md`
    *   Example: `prospect_canotera_legal_ai.md`

### File Structure
Each markdown file should follow this template:

```markdown
# <Role Title> - <Company Name>

**Company:** <Name>
**Website:** <URL>
**Job Link:** [Link to the specific job post - MANDATORY & VERIFIED]
**Location:** <City, Country>
**Domain:** <Industry/Domain>
**Stage/Posted:** <Funding Stage or Posting Date>

## About the Company
<Brief description of the company and what makes them interesting>

## The Role
<High-level summary of the position>

### Key Responsibilities
*   <List of key duties>

### Requirements
*   <List of key requirements>

### Why it's "Cool"
*   <Reasons why this fits the specific "interesting product" criteria>

**Action:** <Recommended next step>
```

### Ranked results - Maintenance
*   **Ranked Results:** Every new execution must create or refine the file `search_results_ranked.md` and add the new results to the table, maintaining the ranking by fit.

Now every new result, create (or update) a table of all items ranked by fit. the file for the table should be `search_results_ranked.md`
For each item have the company name, the role, why it's cool, a link to the md file, and a link to the job (or to the company if not available)

