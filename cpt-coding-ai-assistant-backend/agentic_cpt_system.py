import os
import pandas as pd
from typing import Dict, List, Optional
from langchain.agents import Tool, AgentExecutor, create_react_agent
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import PromptTemplate
from langchain.schema import AgentAction, AgentFinish
import re
import time
from hcpcs_lookup import HCPCSLookup 
from openai import OpenAI

try:
    from dotenv import load_dotenv
except Exception:
    def load_dotenv(*_args, **_kwargs):
        return False

load_dotenv() 
client = OpenAI() #side load OpenAI Client for web search 
DEFAULT_AGENT_MODEL = os.getenv("OPENAI_AGENT_MODEL", "gpt-4.1")
DEFAULT_WEB_MODEL = os.getenv("OPENAI_WEB_MODEL", "gpt-4.1")

class AgenticCPTSystem:
    def __init__(self, lookup, openai_api_key):
        self.lookup = lookup  
        
        self.llm = ChatOpenAI (
            model=DEFAULT_AGENT_MODEL,
            temperature=0,
        )
        
        
        self.tools = self._create_tools()
        self.agent = self._create_agent()
    
    def enrich_llm_codes_with_descriptions(self, extracted_codes_text, lookup):

        lines = extracted_codes_text.strip().split('\n')
        enriched = []
        for line in lines:
            code = line.strip()
            #if we find a code, 
            if re.match(r'^([A-Z]\d{4}|\d{5})$', code): # match 5 digits (CPT) or 1 letter + 4 digits (HCPCS)
                desc = lookup.lookup(code)
                enriched.append(f"{code} - {desc}")

        return "\n".join(enriched)
        
    def web_search_missing_code_descriptions(self, codes): 
        
        response = client.responses.create(
            model=DEFAULT_WEB_MODEL,
            tools=[{"type": "web_search_preview"}],
            input=f"""I have these medical codes with descriptions from a local lookup table:
        {codes}
        Some descriptions may be incomplete, generic, missing, or unclear. Please:
        1. Review each code-description pair
        2. For any codes that need better/more detailed descriptions, search for the official medical descriptions. 
        3. If all of the codes are too similar, find detailed descriptions for each code 
        4. Return ALL codes in the exact same format, but with improved descriptions where needed
        5. If codes are deleted, or dont exist, just return description as DOES NOT EXIST 

        Return format:
        [CODE] - [DESCRIPTION]

        Example: 

        23454 - excision of a cyst 

        ONLY RETURN THE CODES IN THAT FORMAT. 
        
        Keep good descriptions as-is, only improve the ones that need it.
        """
            )
    
        return response.output_text

    def _create_tools(self) -> List[Tool]:
        #create tools for the agent
        
        def lookup_codes_local(codes_text: str) -> str:
            try:
                return self.enrich_llm_codes_with_descriptions(codes_text, self.lookup)
            except Exception as e:
                return f"Error in local lookup: {str(e)}"
        
        def web_search_missing_codes(codes_text: str) -> str: 
            #web search for codes not found locally 
            try: 
                return self.web_search_missing_code_descriptions(codes_text)
            except Exception as e:
                return f"Error in web search: {str(e)}"


        return [
            Tool(
                name="lookup_codes_local", #use csv lookup table to find descriptions 
                func=lookup_codes_local,
                description="Look up code descriptions using the local lookup table"
            ), 
            Tool(
                name="web_search_missing_codes", 
                func=web_search_missing_codes, 
                description="Search the web for medical codes not found in csv file" 
            )
        ]
    
    def _create_agent(self) -> AgentExecutor:
        """Create the ReAct agent"""
    
        template = """You are an expert medical coding assistant. Determine what is the proper Medical Code for the following description of a patient encounter

        AVAILABLE TOOLS: 
        - lookup_codes_local: looks up medical code descriptions in local lookup table
        - web_search_missing_codes: searches web for codes with poor/missing descriptions

        CRITICAL WORKFLOW:
        1. If you think it is a ICD-10 code (contain dots like M17.0): Skip local lookup, use web_search immediately
        2. If you think it is a CPT/HCPCS codes (5 digits or letter+4 digits): Always try lookup_codes_local first
        3. Use web_search when Local Lookup codes is too vague
        4. If you think it is between multiple codes, or, the encounter includes multiple codes, include them. 
        5. If the multiple codes are too similar, use web search to output the specific differentiations between the codes found in the CPT Code Lookup


        Format:
        Question: [the question to answer]
        Thought: [analysis]
        Action: [tool_name from: {tool_names}]
        Action Input: [input for the tool]
        Observation: [tool results]
        [...repeat Thought/Action/Observation cycle as needed...]
        Thought: I now know the final answer
        Final Answer: "The code is 'code' - 'description of code' "


        You have access to these tools:
        {tools}

        Question: {input}
        Thought: {agent_scratchpad}"""
        
        prompt = PromptTemplate.from_template(template)
        
        agent = create_react_agent(self.llm, self.tools, prompt)
        
        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            max_iterations=6,
            handle_parsing_errors=True
        )
    
    
    
    
if __name__ == "__main__":
    # use the existing HCPCSLookup instance
    lookup = HCPCSLookup()
    lookup.load_from_csv('PPRRVU23_JAN.csv')  
    
    system = AgenticCPTSystem(lookup, anthropic_api_key=os.getenv("OPENAI_API_KEY"))
    
