from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()
llm = ChatOpenAI(model_name="gpt-4o-mini", temperature=0)
resp = llm.invoke("Say hi in 10 different languages")
print(resp.content)