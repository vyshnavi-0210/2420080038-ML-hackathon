import React, { useState, useRef } from 'react';
import Tesseract from 'tesseract.js';

const LabelScanner = ({ onScanComplete }) => {
    const [scanning, setScanning] = useState(false);
    const [processing, setProcessing] = useState(false);
    const [extractedText, setExtractedText] = useState('');
    const videoRef = useRef(null);
    const canvasRef = useRef(null);

    // Start camera
    const startCamera = async () => {
        setScanning(true);
        try {
        const stream = await navigator.mediaDevices.getUserMedia({ 
            video: { facingMode: 'environment' } 
        });
        if (videoRef.current) {
            videoRef.current.srcObject = stream;
            videoRef.current.play();
        }
        } catch (err) {
        console.error('Camera error:', err);
        alert('Unable to access camera');
        }
    };

    // Capture image and extract text using OCR
    const captureAndExtract = async () => {
        if (!videoRef.current) return;
        
        setProcessing(true);
        
        // Capture image from video
        const canvas = canvasRef.current;
        const context = canvas.getContext('2d');
        canvas.width = videoRef.current.videoWidth;
        canvas.height = videoRef.current.videoHeight;
        context.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
        
        // Get image data
        const imageData = canvas.toDataURL('image/jpeg');
        
        // Extract text using Tesseract OCR
        const { data: { text } } = await Tesseract.recognize(
        imageData,
        'eng',
        {
            logger: m => console.log(m)
        }
        );
        
        setExtractedText(text);
        parseLabelText(text);
        setProcessing(false);
    };

    // Parse extracted text to find dates and food type
    const parseLabelText = (text) => {
        // Common date patterns
        const datePatterns = [
        /\d{2}[/-]\d{2}[/-]\d{4}/g,  // DD/MM/YYYY or MM/DD/YYYY
        /\d{4}[/-]\d{2}[/-]\d{2}/g,  // YYYY-MM-DD
        /(?:MFG|MANUFACTURING|MANUFACTURE|PACKED)[:\s]*(\d{2}[/-]\d{2}[/-]\d{4})/gi,
        /(?:EXP|EXPIRY|EXPIRES|BEST BEFORE)[:\s]*(\d{2}[/-]\d{2}[/-]\d{4})/gi,
        /(?:USE BY)[:\s]*(\d{2}[/-]\d{2}[/-]\d{4})/gi
        ];
        
        // Food type keywords
        const foodKeywords = {
        'Milk': ['MILK', 'DAIRY', 'PASTEURIZED', 'FULL CREAM', 'TONED'],
        'Cheese': ['CHEESE', 'PANEER', 'CURD', 'YOGURT'],
        'Chicken': ['CHICKEN', 'POULTRY', 'BROILER'],
        'Fish': ['FISH', 'SEAFOOD', 'SALMON', 'TUNA'],
        'Bread': ['BREAD', 'BUN', 'ROTI', 'PASTRY'],
        'Curd': ['CURD', 'YOGURT', 'DAHI'],
        'Paneer': ['PANEER', 'COTTAGE CHEESE']
        };
        
        let manufacturingDate = null;
        let expiryDate = null;
        let detectedFood = null;
        
        // Extract dates
        for (const pattern of datePatterns) {
        const matches = text.match(pattern);
        if (matches) {
            for (const match of matches) {
            const dateMatch = match.match(/\d{2,4}[-/]\d{2}[-/]\d{2,4}/);
            if (dateMatch) {
                let dateStr = dateMatch[0];
                // Convert to YYYY-MM-DD format
                if (dateStr.includes('/')) {
                const parts = dateStr.split('/');
                if (parts[0].length === 4) {
                    dateStr = `${parts[0]}-${parts[1]}-${parts[2]}`;
                } else {
                    dateStr = `20${parts[2]}-${parts[1]}-${parts[0]}`;
                }
                }
                
                // Check if it's manufacturing or expiry
                const lowerText = text.toLowerCase();
                if (lowerText.includes('mfg') || lowerText.includes('manufactur') || lowerText.includes('packed')) {
                manufacturingDate = dateStr;
                } else if (lowerText.includes('exp') || lowerText.includes('best before') || lowerText.includes('use by')) {
                expiryDate = dateStr;
                }
            }
            }
        }
        }
        
        // Detect food type
        const upperText = text.toUpperCase();
        for (const [food, keywords] of Object.entries(foodKeywords)) {
        for (const keyword of keywords) {
            if (upperText.includes(keyword)) {
            detectedFood = food;
            break;
            }
        }
        if (detectedFood) break;
        }
        
        // Stop camera
        stopCamera();
        
        // Return extracted data
        onScanComplete({
        food_type: detectedFood || 'Milk',
        manufacturing_date: manufacturingDate,
        expiry_date: expiryDate,
        raw_text: text
        });
    };

    const stopCamera = () => {
        if (videoRef.current && videoRef.current.srcObject) {
        const tracks = videoRef.current.srcObject.getTracks();
        tracks.forEach(track => track.stop());
        videoRef.current.srcObject = null;
        }
        setScanning(false);
    };

    return (
        <div style={{ marginBottom: '20px' }}>
        {!scanning ? (
            <button
            onClick={startCamera}
            style={{
                width: '100%',
                padding: '12px',
                background: '#28a745',
                color: 'white',
                border: 'none',
                borderRadius: '10px',
                cursor: 'pointer',
                fontSize: '16px'
            }}
            >
            📷 Scan Food Label
            </button>
        ) : (
            <div style={{ border: '2px solid #667eea', borderRadius: '10px', padding: '10px' }}>
            <video
                ref={videoRef}
                style={{ width: '100%', borderRadius: '10px' }}
                autoPlay
                playsInline
            />
            <canvas ref={canvasRef} style={{ display: 'none' }} />
            <div style={{ display: 'flex', gap: '10px', marginTop: '10px' }}>
                <button
                onClick={captureAndExtract}
                disabled={processing}
                style={{
                    flex: 1,
                    padding: '10px',
                    background: '#007bff',
                    color: 'white',
                    border: 'none',
                    borderRadius: '5px',
                    cursor: 'pointer'
                }}
                >
                {processing ? '📖 Reading Label...' : '📸 Capture & Read'}
                </button>
                <button
                onClick={stopCamera}
                style={{
                    flex: 1,
                    padding: '10px',
                    background: '#dc3545',
                    color: 'white',
                    border: 'none',
                    borderRadius: '5px',
                    cursor: 'pointer'
                }}
                >
                ❌ Cancel
                </button>
            </div>
            {processing && (
                <p style={{ textAlign: 'center', marginTop: '10px', fontSize: '12px' }}>
                🔄 Processing image with OCR...
                </p>
            )}
            {extractedText && (
                <div style={{ marginTop: '10px', padding: '10px', background: '#f0f0f0', borderRadius: '5px' }}>
                <p style={{ fontSize: '12px', margin: 0 }}>
                    <strong>Extracted Text:</strong><br/>
                    {extractedText.substring(0, 200)}...
                </p>
                </div>
            )}
            </div>
        )}
        </div>
    );
};

export default LabelScanner;