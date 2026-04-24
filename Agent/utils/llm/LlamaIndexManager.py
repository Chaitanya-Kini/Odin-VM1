from llama_index.core.embeddings import resolve_embed_model
from llama_index.llms.ollama import Ollama
from llama_index.core import VectorStoreIndex, SimpleDirectoryReader, Settings, load_index_from_storage, StorageContext
from llama_parse import LlamaParse
from llama_index.core.indices.list import ListIndex
import time
import os
# import logging # Removed logging import

os.environ["LLAMA_CLOUD_API_KEY"] = "llx-TuxnaMbo4c7TYeo9EjxpZX4oPMxEDAsX4a8AuxogvurFbklO"
# logger = GenesisLogger.get_instance() # Removed logger initialization

class clsLlamaIndexManager:
        _instance = None

        @staticmethod
        def get_instance():
            if clsLlamaIndexManager._instance == None:
                clsLlamaIndexManager._instance = clsLlamaIndexManager()
            else:
                # logger.info("Instance Found") # Removed logging
                pass
            return clsLlamaIndexManager._instance

        def __new__(cls,*args, **kwargs):
           if not cls._instance:
             cls._instance = super().__new__(cls)
           return cls._instance

        def __init__(self):

            Settings.llm = Ollama(model="llama3.1:8b", request_timeout=60.0, temperature=0)
            Settings.embed_model = resolve_embed_model("local:BAAI/bge-small-en-v1.5")

            self.base_vectorstore_dir = str(os.getenv("VECTOR_STORE_PATH"))
            if not os.path.exists(self.base_vectorstore_dir):
                os.makedirs(self.base_vectorstore_dir)

            # Dictionary to keep track of loaded indexes and directories
            self.query_engine_dic = {}

            ## for loop for all the directories.
            project_folders = os.listdir(self.base_vectorstore_dir)
            for project_name in project_folders:
                project_vectorstore_path = os.path.join(self.base_vectorstore_dir, project_name)

                if not os.path.exists(os.path.join(self.base_vectorstore_dir,project_name, "default__vector_store.json")):

                    data_dir = "./data"
                    if os.path.exists(os.path.join(data_dir,project_name)):
                        for filename in os.listdir(os.path.join(data_dir,project_name)):
                            file_path = os.path.join(data_dir,project_name,filename)
                            documents = LlamaParse(result_type="text").load_data(file_path)
                            #documents = SimpleDirectoryReader("./data").load_data()
                            index = VectorStoreIndex.from_documents(documents)

                            # save index to disk
                            index.storage_context.persist(persist_dir=project_vectorstore_path)
                            self.query_engine_dic[project_name] = index
                else:
                    # logger.debug("loading existing index") # Removed logging
                    storage_context = StorageContext.from_defaults(persist_dir=project_vectorstore_path)
                    index = load_index_from_storage(storage_context=storage_context)
                    self.query_engine_dic[project_name] = index

                self.query_engine = self.query_engine_dic[project_name].as_query_engine()

        def generate_embeddings(self, text):
            embeddings = Settings.embed_model.get_text_embedding(text)
            return embeddings


        def run_ingest(self,filename,project_name):

            try:
                # Ensure the project data directory exists
                file_path = os.path.join(os.getenv("DATA_PATH"), project_name,filename)

                #print("filepath",file_path)
                # Check if the document exists
                if not os.path.isfile(file_path):
                    # logger.error(f"File {filename} not found") # Removed logging
                    return

                project_vectorstore_path = os.path.join(self.base_vectorstore_dir, project_name)
                #print(project_vectorstore_path)
                # Load document data

                documents = LlamaParse(result_type="text").load_data(file_path)
                index = VectorStoreIndex.from_documents(documents)
                index.storage_context.persist(persist_dir=project_vectorstore_path)
                # Update the in-memory index and directory
                self.query_engine_dic[project_name] = index
                # logger.info(f"Document {filename} ingested and stored in {project_vectorstore_path}") # Removed logging
                return True

            except Exception as e:
                #print("error in ingest",e)
                # logger.error(e) # Removed logging
                raise Exception(e)
        '''
        def run_ingest2(self, file_path, project_name):
            try:
                # Load document data from the file
                documents = LlamaParse(result_type="text").load_data(file_path)
                index = VectorStoreIndex.from_documents(documents)

                #save the index in memory for later retrieval
                self.query_engine_dic[project_name] = index

                # Return the index without saving it
                return index
            except Exception as e:
                # logger.error(e) # Removed logging
                raise e
        '''

        #for doc testcase funtion with no ingesting
        def get_index(self, project_name):
            if project_name in self.query_engine_dic:
                return self.query_engine_dic[project_name]
            else:
                raise ValueError(f"No index found for project '{project_name}'")


        def run_ingest2(self, file_path, project_name):
            try:
                # Load document data from the file
                # --- CHANGE: Using SimpleDirectoryReader for text files
                documents = SimpleDirectoryReader(input_files=[file_path]).load_data()
                index = VectorStoreIndex.from_documents(documents)
                #save the index in memory for later retrieval
                self.query_engine_dic[project_name] = index

                # Return the index without saving it
                return index
            except Exception as e:
                # logger.error(e) # Removed logging
                raise e

        def getQueryEngine(self, projectname):

            if isinstance(projectname, list):
                # Assuming projectname is a list of strings, join them into a single string
                project_key = "_".join(projectname)
            else:
                # Assume projectname is already a string
                project_key = projectname

            if project_key not in self.query_engine_dic:
                # logger.debug(f"No query engine found for project '{project_key}'") # Removed logging
                return None

            return self.query_engine_dic[project_key].as_query_engine()

        ''' Get Query Engine for specific File '''
        def getQueryEngine_forDoc(self, projectname, filepaths):

            try:
                #documents = SimpleDirectoryReader(input_files=filepaths).load_data()
                #documents = SimpleDirectoryReader(input_dir=filepaths).load_data()
                #index = ListIndex.from_documents(documents)

                for filepath in filepaths:
                    print (filepath)

                documents = LlamaParse(result_type="text").load_data(filepaths)
                print (documents)
                index = VectorStoreIndex.from_documents(documents)
                return index.as_query_engine()
            except Exception as e:
                raise e
