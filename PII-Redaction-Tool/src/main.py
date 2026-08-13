from docx import Document

input_file = "input/Red Herring Prospectus.docx"
document = Document(input_file)
print("Document loaded successfully")
print("Number of paragraphs:", len(document.paragraphs))
for paragraph in document.paragraphs[:10]:
    print(paragraph.text)
