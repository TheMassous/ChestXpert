<div align="center">

<img src="docs/images/banner.webp" alt="ChestXpert reads chest X-rays, puts likely pneumonia first and shows where the model looked" width="100%">

![PyTorch](https://img.shields.io/badge/PyTorch-101326?logo=pytorch&logoColor=ee4c2c)
![Hugging Face](https://img.shields.io/badge/Hugging_Face-101326?logo=huggingface&logoColor=ffd21e)
![FastAPI](https://img.shields.io/badge/FastAPI-101326?logo=fastapi&logoColor=009688)
![React](https://img.shields.io/badge/React_18-101326?logo=react&logoColor=61dafb)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-101326?logo=tailwindcss&logoColor=38bdf8)
![SQLite](https://img.shields.io/badge/SQLite-101326?logo=sqlite&logoColor=4f8fcf)

**[See it on my portfolio →](https://adem-massous.dev/#chestxpert)**

</div>

> [!IMPORTANT]
> ChestXpert is an educational project, not a medical device. Don't use it to make decisions about a patient.

## Why ChestXpert

When X-rays pile up, urgent cases should come first. ChestXpert looks at each chest X-ray, estimates whether it shows pneumonia and suggests an order. The radiologist makes the final call.

Everything runs on your own computer: the images, the patients and the models. Internet access is only needed to download the models the first time.

## What it does

<table>
<tr>
<td width="50%"><img src="docs/images/dashboard.webp" alt="The dashboard, with cases sorted from critical to normal"><br><b>Sorts the cases.</b> Likely pneumonia goes to the top, with the model's confidence next to each result.</td>
<td width="50%"><img src="docs/images/upload.webp" alt="The result shown after uploading an X-ray"><br><b>Analyzes an X-ray.</b> Pick a patient, upload an image and get the result with both probabilities.</td>
</tr>
<tr>
<td><img src="docs/images/analysis.webp" alt="An X-ray, its attention map and the validation buttons"><br><b>Shows where the model looked.</b> An attention map is laid over the X-ray, and the radiologist validates or rejects the result.</td>
<td><img src="docs/images/report.webp" alt="A generated PDF report"><br><b>Writes a PDF report.</b> It gathers the X-ray, the attention map, the result and its priority.</td>
</tr>
</table>

## How it works

```mermaid
flowchart LR
    UI["Web app<br/>React"] <--> API["API<br/>FastAPI"]
    API <--> DB[(SQLite)]
    API --> VIT["Vision Transformer<br/>normal or pneumonia"]
    VIT --> MAP["Attention map"]
    VIT --> PRIO["Priority"]
    API --> GPT["BioGPT<br/>report text"]
    GPT --> PDF["PDF report"]
    MAP --> PDF
```

1. **Predict.** A pretrained Vision Transformer gives two probabilities: normal and pneumonia.
2. **Prioritize.** Pneumonia above 70% confidence is critical, and any other pneumonia is urgent. The rest is normal.
3. **Explain.** The attention of the model's last layer becomes a color map: warm areas are the ones it looked at most.
4. **Report.** BioGPT, a medical language model, writes the clinical impression. If its answer is unusable, a plain sentence replaces it.

## Results

I ran the model on the 624 test images of the public [chest X-ray dataset](https://huggingface.co/datasets/hf-vision/chest-xray-pneumonia), with the same settings as the app:

| | Predicted normal | Predicted pneumonia |
|---|---|---|
| **Normal** (234) | 218 | 16 |
| **Pneumonia** (390) | 13 | 377 |

That is **95.4% correct**, with 97% of the pneumonia cases found. Real use would be harder:

- The images come from a single hospital and from children aged one to five.
- The model's author reports 95.5% on an evaluation set they also used while training, so these figures are probably optimistic.
- The model only knows two answers. It can't detect anything else, such as a fracture or a tumor.
- Sometimes the attention map lights up the edges of the image rather than the lungs. It's a clue, not proof.
- The findings and recommendations in the PDF are standard texts chosen from the result. The model doesn't check the heart, the bones or the pleura.

## Run it

You need Python 3.11 and Node.js 22.12 or newer (20.19+ also works). A graphics card is optional.

**1. Start the API**

```bash
git clone https://github.com/TheMassous/ChestXpert.git
cd ChestXpert/backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python setup.py                 # creates the folders, .env, database and demo account
uvicorn main:app
```

**2. Start the web app**, in a second terminal

```bash
cd ChestXpert/frontend
npm install
npm run dev
```

Open http://localhost:5173 and log in with the demo account: `doctor@hospital.com` / `secure123`.

The first analysis downloads the Vision Transformer, and the first report downloads BioGPT (about 1.5 GB). Before you put the app on a network, set your own `SECRET_KEY` in `backend/.env` and remove the demo account.

To run the tests:

```bash
cd backend
python -m pytest tests
```

## Inside the repository

| Folder | Role |
|---|---|
| `backend/routers` | API: login, patients, analyses and reports |
| `backend/services` | Prediction, attention map, report text and PDF |
| `backend/tests` | API tests |
| `frontend/src` | Web app: login, dashboard, upload and analysis pages |
| `data` | X-rays, attention maps and reports, stored locally |

The API documentation is at http://localhost:8000/docs while the server is running.

## Credits

- Prediction model: [vit-finetuned-chest-xray-pneumonia](https://huggingface.co/nickmuchi/vit-finetuned-chest-xray-pneumonia) by nickmuchi (Apache 2.0). I didn't train it.
- Report text: [BioGPT](https://huggingface.co/microsoft/BioGPT) by Microsoft.
- X-rays in the pictures: Kermany et al., Guangzhou Women and Children's Medical Center, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The heatmaps were added by ChestXpert, and the patient names are made up.

The code is under the [MIT license](LICENSE), with a medical disclaimer.

## Author

**Adem Massous**, engineering student in AI, data and computer science at EILCO.
[Portfolio](https://adem-massous.dev) · [LinkedIn](https://www.linkedin.com/in/ademmassous/) · [GitHub](https://github.com/TheMassous)
