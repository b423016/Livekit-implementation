import { useEffect } from 'react';
import {
  LiveKitRoom,
  useVoiceAssistant,
  useDataChannel,
  RoomAudioRenderer,
  StartAudio,
} from '@livekit/components-react';
import { PhoneOff } from 'lucide-react';

const LIVEKIT_URL = import.meta.env.VITE_LIVEKIT_URL;
if (!LIVEKIT_URL) console.error('[VoiceOrb] VITE_LIVEKIT_URL is not set. Set it in frontend/.env');

/** Inner component — must be inside <LiveKitRoom> to use hooks */
function OrbInner({ onLatexMessage, onUiSync }) {
  const { state } = useVoiceAssistant();
  const isSpeaking = state === 'speaking';

  // Listen on the 'latex' data channel
  const { message: latexMessage } = useDataChannel('latex');

  useEffect(() => {
    if (!latexMessage) return;
    try {
      const decoded = new TextDecoder().decode(latexMessage.payload);
      const parsed = JSON.parse(decoded);
      onLatexMessage(parsed.type, parsed.text ?? '');
    } catch (e) {
      console.warn('Failed to parse LaTeX data channel message', e);
    }
  }, [latexMessage, onLatexMessage]);

  const { message: uiMessage } = useDataChannel('ui');
  
  useEffect(() => {
    if (!uiMessage) return;
    try {
      const decoded = new TextDecoder().decode(uiMessage.payload);
      const parsed = JSON.parse(decoded);
      if (parsed.type === 'ui_sync' && onUiSync) {
        onUiSync(parsed.target);
      }
    } catch (e) {
      console.warn('Failed to parse UI data channel message', e);
    }
  }, [uiMessage, onUiSync]);

  const statusMap = {
    connecting:   'CONNECTING',
    listening:    'LISTENING',
    thinking:     'THINKING',
    speaking:     'SPEAKING',
    disconnected: 'DISCONNECTED',
  };

  return (
    <>
      <div className="orb-sphere">
        <div className="orb-nebula" />
        {isSpeaking && (
          <div className="orb-waves">
            {[...Array(7)].map((_, i) => (
              <div key={i} className="orb-wave-bar" />
            ))}
          </div>
        )}
        <div className="orb-status">{statusMap[state] || 'IDLE'}</div>
      </div>
      <RoomAudioRenderer />
      <StartAudio label="Click to allow audio" />
    </>
  );
}

export default function VoiceOrb({ sessionData, onEndCall, onLatexMessage, onUiSync }) {
  const { livekit_token } = sessionData;

  return (
    <div className="orb-container">
      <div className="orb-wrapper">
        <div className="orb-ring orb-ring-1" />
        <div className="orb-ring orb-ring-2" />
        <div className="orb-ring orb-ring-3" />

        <LiveKitRoom
          token={livekit_token}
          serverUrl={LIVEKIT_URL}
          audio={true}
          video={false}
          connect={true}
          style={{ position: 'absolute', inset: 0 }}
        >
          <OrbInner onLatexMessage={onLatexMessage} onUiSync={onUiSync} />
        </LiveKitRoom>
      </div>

      <button className="orb-end-btn" onClick={onEndCall}>
        <PhoneOff size={11} /> End Session
      </button>
    </div>
  );
}
