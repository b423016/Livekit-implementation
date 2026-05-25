import { useState } from 'react';
import { 
  LiveKitRoom, 
  RoomAudioRenderer, 
  BarVisualizer,
  useVoiceAssistant,
  DisconnectButton
} from '@livekit/components-react';
import '@livekit/components-styles';
import { PhoneOff, Mic } from 'lucide-react';

// LiveKit URL mapped from our backend's .env 
// (Ensure your Vite app connects to the right LiveKit Cloud WS)
// We will hardcode it for now or assume it's passed or available.
// The LiveKit Cloud URL: wss://resume-reader-cgolnlhh.livekit.cloud
const LIVEKIT_URL = "wss://resume-reader-cgolnlhh.livekit.cloud";

export default function ActiveCall({ sessionData, onEndCall }) {
  const { livekit_token, session_id } = sessionData;

  return (
    <LiveKitRoom
      serverUrl={LIVEKIT_URL}
      token={livekit_token}
      connect={true}
      audio={true} // Requests microphone permission immediately
      video={false}
      onDisconnected={onEndCall}
      className="call-container"
    >
      <div className="status-badge">
        <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#34d399' }} />
        Connected to Agent
      </div>

      <div style={{ margin: '2rem 0', display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
        <AgentVisualizer />
        <p style={{ marginTop: '1rem', color: 'var(--text-primary)', fontWeight: 500 }}>
          Speak into your microphone...
        </p>
      </div>

      <RoomAudioRenderer />
      
      <DisconnectButton>
        <button className="danger">
          <PhoneOff size={18} />
          End Call
        </button>
      </DisconnectButton>
    </LiveKitRoom>
  );
}

function AgentVisualizer() {
  const { state, audioTrack } = useVoiceAssistant();

  // state can be 'disconnected', 'connecting', 'initializing', 'listening', 'thinking', 'speaking'
  
  return (
    <div style={{ position: 'relative' }}>
      {/* Our custom CSS orb */}
      <div className="voice-orb" style={{ 
        boxShadow: state === 'speaking' ? '0 0 30px 10px rgba(109, 40, 217, 0.4)' : 'none',
        animationDuration: state === 'speaking' ? '1s' : '3s'
      }}>
        <Mic size={40} color="white" opacity={0.8} />
      </div>

      {/* LiveKit built-in bar visualizer wrapped around the orb */}
      {audioTrack && (
        <div style={{ position: 'absolute', bottom: -40, left: '50%', transform: 'translateX(-50%)' }}>
          <BarVisualizer 
            state={state} 
            barCount={5} 
            trackRef={audioTrack} 
            style={{ height: 40 }}
          />
        </div>
      )}
    </div>
  );
}
