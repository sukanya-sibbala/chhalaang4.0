import React, { useState, useRef, useEffect } from 'react';
import Webcam from 'react-webcam';
import axios from 'axios';
import { Mic, Video, Square, Brain, Download } from 'lucide-react';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function App() {
  const [isRecording, setIsRecording] = useState(false);
  const [transcriptions, setTranscriptions] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const webcamRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const websocketRef = useRef(null);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: true,
        video: true
      });

      if (webcamRef.current) {
        webcamRef.current.srcObject = stream;
      }

      // Setup WebSocket connection
      websocketRef.current = new WebSocket(`ws://${window.location.host}/ws/transcribe`);
      
      websocketRef.current.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'transcription') {
          setTranscriptions(prev => [...prev, {
            text: data.data,
            timestamp: new Date().toLocaleTimeString()
          }]);
        } else if (data.type === 'questions') {
          setQuestions(prev => [...prev, ...data.data]);
        }
      };

      // Setup media recorder
      mediaRecorderRef.current = new MediaRecorder(stream, {
        mimeType: 'audio/webm;codecs=opus'
      });

      mediaRecorderRef.current.ondataavailable = (event) => {
        if (event.data.size > 0 && websocketRef.current?.readyState === WebSocket.OPEN) {
          // Convert blob to array buffer and send
          const reader = new FileReader();
          reader.onload = () => {
            websocketRef.current.send(reader.result);
          };
          reader.readAsArrayBuffer(event.data);
        }
      };

      mediaRecorderRef.current.start(1000); // Collect data every second
      setIsRecording(true);

      // Create new session
      const response = await axios.post(`${API_BASE_URL}/api/v1/sessions/start`, {
        patient_id: 'patient-123',
        doctor_id: 'doctor-456'
      });
      setSessionId(response.data.session_id);

    } catch (error) {
      console.error('Error starting recording:', error);
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
    }
    if (websocketRef.current) {
      websocketRef.current.close();
    }
    setIsRecording(false);
  };

  const exportTranscript = () => {
    const transcript = transcriptions.map(t => 
      `[${t.timestamp}] ${t.text}`
    ).join('\n');
    
    const blob = new Blob([transcript], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `transcript-${sessionId}.txt`;
    a.click();
  };

  return (
    <div className="min-h-screen bg-gray-100">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <h1 className="text-2xl font-bold text-gray-900">ACKO TeleMER</h1>
          <p className="text-sm text-gray-600">AI-powered Medical Encounter Recording</p>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Video and Controls */}
          <div className="space-y-4">
            <div className="bg-white rounded-lg shadow-md p-4">
              <Webcam
                ref={webcamRef}
                audio={false}
                mirrored
                className="w-full h-64 rounded-lg bg-gray-200"
              />
              
              <div className="mt-4 flex justify-center space-x-4">
                {!isRecording ? (
                  <button
                    onClick={startRecording}
                    className="flex items-center px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700"
                  >
                    <Mic className="w-5 h-5 mr-2" />
                    Start Recording
                  </button>
                ) : (
                  <button
                    onClick={stopRecording}
                    className="flex items-center px-4 py-2 bg-gray-600 text-white rounded-md hover:bg-gray-700"
                  >
                    <Square className="w-5 h-5 mr-2" />
                    Stop Recording
                  </button>
                )}
                
                <button
                  onClick={exportTranscript}
                  disabled={transcriptions.length === 0}
                  className="flex items-center px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
                >
                  <Download className="w-5 h-5 mr-2" />
                  Export
                </button>
              </div>
            </div>

            {/* Questions Panel */}
            <div className="bg-white rounded-lg shadow-md p-4">
              <h3 className="text-lg font-semibold mb-3 flex items-center">
                <Brain className="w-5 h-5 mr-2 text-green-600" />
                AI-Generated Questions
              </h3>
              <div className="space-y-2 max-h-60 overflow-y-auto">
                {questions.map((q, index) => (
                  <div key={index} className="p-3 bg-blue-50 rounded-lg">
                    <p className="text-sm text-blue-800">{q.question}</p>
                    {q.category && (
                      <span className="text-xs text-blue-600 bg-blue-100 px-2 py-1 rounded-full">
                        {q.category}
                      </span>
                    )}
                  </div>
                ))}
                {questions.length === 0 && (
                  <p className="text-gray-500 text-sm">Questions will appear here as the conversation progresses</p>
                )}
              </div>
            </div>
          </div>

          {/* Transcription Panel */}
          <div className="bg-white rounded-lg shadow-md p-4">
            <h3 className="text-lg font-semibold mb-3">Real-time Transcription</h3>
            <div className="h-96 overflow-y-auto space-y-3">
              {transcriptions.map((transcription, index) => (
                <div key={index} className="p-3 bg-gray-50 rounded-lg">
                  <div className="flex justify-between items-start mb-1">
                    <span className="text-xs text-gray-500">{transcription.timestamp}</span>
                    <span className="text-xs bg-green-100 text-green-800 px-2 py-1 rounded-full">
                      {transcription.confidence}% confident
                    </span>
                  </div>
                  <p className="text-gray-800">{transcription.text}</p>
                </div>
              ))}
              {transcriptions.length === 0 && (
                <div className="text-center text-gray-500 py-12">
                  <Mic className="w-12 h-12 mx-auto mb-3 opacity-50" />
                  <p>Recording will start when you click "Start Recording"</p>
                </div>
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;