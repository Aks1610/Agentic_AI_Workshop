from langchain_ollama import ChatOllama
llm = ChatOllama(model="mistral:latest", temperature=0)
resp = llm.invoke("Say hi in 10 different indian languages")
print(resp.content)