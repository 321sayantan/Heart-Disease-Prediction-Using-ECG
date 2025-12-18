# Setting Up Google Gemini API for Medical Recommendations

## How to Get Your Free Gemini API Key

1. **Visit Google AI Studio**
   - Go to: https://makersuite.google.com/app/apikey
   - Sign in with your Google account

2. **Create API Key**
   - Click "Create API Key"
   - Choose "Create API key in new project" (or use existing project)
   - Copy your API key

3. **Important Notes**
   - **FREE TIER**: 60 requests per minute
   - Keep your API key private (don't share publicly)
   - Each API key is tied to your Google account

## Using the Enhanced Streamlit App

### New Features Added:

1. **AI Medical Recommendations**
   - Enable "AI Recommendations" checkbox in sidebar
   - Paste your Gemini API key
   - After ECG analysis, get personalized medical insights

2. **Emergency Action Guidelines**
   - Automatic urgency level detection (Emergency, Urgent, Important, Normal)
   - Specific immediate actions based on diagnosis
   - Color-coded alerts

3. **General Health Tips**
   - Diagnosis-specific health recommendations
   - Lifestyle modifications
   - Dietary suggestions

### What the AI Provides:

1. **Clinical Significance**: Explanation of the diagnosis
2. **Immediate Precautions**: What to do right now
3. **Lifestyle Recommendations**: Diet, exercise, activities to avoid
4. **Medical Follow-up**: Tests needed, when to see a doctor
5. **Medication Considerations**: General medication categories (not prescriptions)
6. **Long-term Management**: Ongoing care recommendations

### Running the App:

```bash
streamlit run streamlit_ecg_app.py
```

## API Usage Limits

**Free Tier (Gemini Pro):**
- 60 requests per minute
- 1500 requests per day
- Perfect for testing and small-scale use

## Example Workflow:

1. Start the Streamlit app
2. Enter patient information (age, sex, height, weight)
3. Check "Enable AI Recommendations" in sidebar
4. Enter your Gemini API key
5. Upload ECG data (.dat/.hea files or .csv)
6. Click "Analyze ECG"
7. View:
   - Model prediction with confidence
   - Probability distribution
   - Emergency action guidelines
   - AI-powered detailed recommendations
   - General health tips
8. Download recommendations as text file

## Privacy & Security:

- Your API key is only used for that session (not stored)
- Patient data is NOT sent to external servers (only diagnosis info)
- All processing happens locally except for the AI recommendation call
- No personal health information is saved

## Troubleshooting:

**API Key Not Working:**
- Check that you copied the entire key
- Verify the key is active in Google AI Studio
- Check you haven't exceeded rate limits

**No Recommendations Generated:**
- Check internet connection
- Verify API key is correct
- Check Gemini API status: https://status.cloud.google.com/

**Error Messages:**
- "API Error 429": Rate limit exceeded, wait a minute
- "API Error 401": Invalid API key
- "API Error 403": API access denied, check permissions

## Disclaimer:

The AI-generated recommendations are for informational purposes only and should be verified by a licensed healthcare provider. This tool is for research and educational purposes.
