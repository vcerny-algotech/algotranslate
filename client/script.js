const form = document.getElementById('translate-form');
const statusDiv = document.getElementById('status');

// Configuration
const API_URL = '<FILL_IN>';

form.addEventListener('submit', async (event) => {
    event.preventDefault();
    msalInstance.acquireTokenSilent({
        ...loginRequest,
        account: msalInstance.getAllAccounts()[0]
    }).then(tokenResponse => {
        // Create a FormData object
        statusDiv.textContent = 'Uploading document...';
        const formData = new FormData();
        const targetLang = document.getElementById('target_lang').value;

        formData.append('target_lang', targetLang);

        // formData.append('target_lang', 'DE'); // For example, German
        // formData.append('source_lang', 'EN'); // Optional
        formData.append('formality', 'prefer_more'); // Optional
        // formData.append('glossary_id', 'your-glossary-id'); // Optional
        // formData.append('output_format', 'pdf'); // Optional

        // Append the file to the FormData object
        const fileInput = document.querySelector('input[type="file"]');
        const file = fileInput.files[0];
        formData.append('file', file);

        fetch(API_URL + 'api/translate/document', {
            method: 'POST',
            headers: {
                'Authorization': `${tokenResponse.idToken}`
                // Note: Do not set 'Content-Type' header to 'multipart/form-data' when using FormData with fetch
            },
            body: formData,
        })
            .then(response => {
                if (!response.ok) {
                    return response.json().then(data => {
                        throw new Error(data.detail);
                    });
                }
                // Assuming the response is a blob (e.g., a translated document)
                return response.blob();
            })
            .then(blob => {
                // Create a link to download the file
                const downloadUrl = URL.createObjectURL(blob);
                const a = document.createElement('a');

                a.href = downloadUrl;
                a.download = 'translated_' + file.name;
                document.body.appendChild(a);
                a.click();
                a.remove();
                URL.revokeObjectURL(downloadUrl);
                statusDiv.textContent = 'Translation completed. File downloaded.';
            })
            .catch(error => {
                statusDiv.textContent = `Error: ${error.message}`;
                console.error('Error:', error);
            });
    }).catch(error => {
        console.error('Error acquiring token silently:', error);
    });
});
