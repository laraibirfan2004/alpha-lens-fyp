import pypdf
import docx2txt
import io

class DocumentProcessor:
    def process_document(self, uploaded_file):
        """
        Extracts text from an uploaded file (PDF, DOCX, TXT)
        and returns the text and simple metrics.
        """
        text = ""
        metrics = {}
        
        try:
            file_type = uploaded_file.type
            
            if file_type == "application/pdf":
                reader = pypdf.PdfReader(uploaded_file)
                for page in reader.pages:
                    text += page.extract_text()
            
            elif file_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document": # DOCX
                # docx2txt processes the file directly
                text = docx2txt.process(uploaded_file)
            
            elif file_type == "text/plain":
                # Read bytes and decode as UTF-8
                stringio = io.StringIO(uploaded_file.getvalue().decode("utf-8"))
                text = stringio.read()
            
            else:
                return f"Error: Unsupported file type '{file_type}'", None

            # Generate simple metrics
            metrics = {
                "Word Count": len(text.split()),
                "Characters": len(text)
            }
            
            return text, metrics

        except Exception as e:
            return f"Error processing document: {str(e)}", None