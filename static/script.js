
document.addEventListener("DOMContentLoaded", function () {

    // Website Link Processing
    const linkInput = document.getElementById("linkInput");
    const linkButton = document.getElementById("linkButton");

    const resultSection = document.getElementById("resultSection");
    const resultTitle = document.getElementById("resultTitle");
    const resultMessage = document.getElementById("resultMessage");
    const importantInfo = document.getElementById("importantInfo");
    const requiredDocs = document.getElementById("requiredDocs");
    const easyExplanations = document.getElementById("easyExplanations");
    const applicationChecklist = document.getElementById("applicationChecklist");
    const extractedText = document.getElementById("extractedText");

    linkButton.addEventListener("click", async function () {

        const url = linkInput.value.trim();

        if (url === "") {
            alert("Please enter an application website link.");
            return;
        }

        try {
            const parsedURL = new URL(url);

            if (parsedURL.protocol !== "http:" &&
                parsedURL.protocol !== "https:") {
                throw new Error("Invalid URL");
            }

        } catch {
            alert("Please enter a valid website URL.");
            return;
        }

        linkButton.disabled = true;
        linkButton.textContent = "Processing...";

        resultSection.hidden = false;
        resultTitle.textContent = "Processing Website";
        resultMessage.textContent = "Please wait...";

        try {

            const response = await fetch("/process-link", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ url: url })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Unable to process website.");
            }

            resultTitle.textContent = data.title;
            resultMessage.textContent = "Website text extracted successfully!";

            importantInfo.innerHTML = "";
            requiredDocs.innerHTML = "";
            easyExplanations.innerHTML = "";
            applicationChecklist.innerHTML = "";

            extractedText.textContent = data.text;

        } catch (error) {

            resultTitle.textContent = "Processing Failed";
            resultMessage.textContent = error.message;

        } finally {

            linkButton.disabled = false;
            linkButton.textContent = "Submit Link";

        }
    });


    // PDF Upload
const pdfInput = document.getElementById("pdfInput");
const pdfButton = document.getElementById("pdfButton");

pdfButton.addEventListener("click", async function () {

    const file = pdfInput.files[0];

    if (!file) {
        alert("Please select a PDF file.");
        return;
    }

    if (!file.name.toLowerCase().endsWith(".pdf")) {
        alert("Only PDF files are allowed.");
        pdfInput.value = "";
        return;
    }

    const formData = new FormData();
    formData.append("pdf", file);

    pdfButton.disabled = true;
    pdfButton.textContent = "Uploading...";

    resultSection.hidden = false;
    resultTitle.textContent = "Processing PDF";
    resultMessage.textContent = "Please wait...";
    importantInfo.innerHTML = "";
    requiredDocs.innerHTML = "";
    easyExplanations.innerHTML = "";
    applicationChecklist.innerHTML = "";
    extractedText.textContent = "";

    try {

        const response = await fetch("/upload-pdf", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "PDF upload failed.");
        }

        
    resultTitle.textContent = data.filename;
    resultMessage.textContent = data.message;

    
// Display Important Information
importantInfo.innerHTML = "";

data.important_information.forEach(item => {
    const li = document.createElement("li");
    li.textContent = item;
    importantInfo.appendChild(li);
});

// Display Required Documents
requiredDocs.innerHTML = "";

data.required_documents.forEach(item => {
    const li = document.createElement("li");
    li.textContent = item.replace(/^\d+\.\s*/, "");
    requiredDocs.appendChild(li);
});

// Display Easy Explanations
easyExplanations.innerHTML = "";

data.simple_explanations.forEach(item => {
    const p = document.createElement("p");
    p.textContent = item.term + ": " + item.explanation;
    easyExplanations.appendChild(p);
});

// Display Application Checklist
applicationChecklist.innerHTML = "";

data.checklist.forEach(item => {
    const label = document.createElement("label");
    const checkbox = document.createElement("input");

    checkbox.type = "checkbox";

    label.appendChild(checkbox);
    label.appendChild(document.createTextNode(" " + item));

    applicationChecklist.appendChild(label);
    applicationChecklist.appendChild(document.createElement("br"));
});

// Display Extracted PDF Text
extractedText.textContent = data.text;



    } catch (error) {

        resultTitle.textContent = "Processing Failed";
        resultMessage.textContent = error.message;

    } finally {

        pdfButton.disabled = false;
        pdfButton.textContent = "Upload PDF";

    }
});


    // Screenshot Upload Validation
    // Screenshot Upload with OCR
const imageInput = document.getElementById("imageInput");
const imageButton = document.getElementById("imageButton");
const imageFileName = document.getElementById("imageFileName");

imageInput.addEventListener("change", function () {
    imageFileName.textContent = imageInput.files.length
        ? imageInput.files[0].name
        : "No file selected";
});

imageButton.addEventListener("click", async function () {

    const file = imageInput.files[0];

    if (!file) {
        alert("Please select a screenshot.");
        return;
    }

    if (!file.type.startsWith("image/")) {
        alert("Please select a valid image.");
        imageInput.value = "";
        return;
    }

    const formData = new FormData();
    formData.append("image", file);

    imageButton.disabled = true;
    imageButton.textContent = "Processing...";

    resultSection.hidden = false;
    resultTitle.textContent = "Processing Screenshot";
    resultMessage.textContent = "Extracting text...";
    importantInfo.innerHTML = "";
    requiredDocs.innerHTML = "";
    easyExplanations.innerHTML = "";
    applicationChecklist.innerHTML = "";
    extractedText.textContent = "";

    try {

        const response = await fetch("/upload-image", {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Image processing failed.");
        }

        resultTitle.textContent = data.filename;
        resultMessage.textContent = data.message;

        data.important_information.forEach(item => {
            const li = document.createElement("li");
            li.textContent = item;
            importantInfo.appendChild(li);
        });

        data.required_documents.forEach(item => {
            const li = document.createElement("li");
            li.textContent = item;
            requiredDocs.appendChild(li);
        });

        data.simple_explanations.forEach(item => {
            const p = document.createElement("p");
            p.textContent = item.term + ": " + item.explanation;
            easyExplanations.appendChild(p);
        });

        data.checklist.forEach(item => {
            const label = document.createElement("label");
            const checkbox = document.createElement("input");

            checkbox.type = "checkbox";

            label.appendChild(checkbox);
            label.appendChild(document.createTextNode(" " + item));

            applicationChecklist.appendChild(label);
            applicationChecklist.appendChild(document.createElement("br"));
        });

        extractedText.textContent = data.text;

    } catch (error) {

        resultTitle.textContent = "Processing Failed";
        resultMessage.textContent = error.message;

    } finally {

        imageButton.disabled = false;
        imageButton.textContent = "Upload Image";

    }
});

});
