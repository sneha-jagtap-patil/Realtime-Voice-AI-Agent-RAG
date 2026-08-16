import { useState, useEffect, useRef, useCallback } from "react";
import {
  usePipecatClient,
  usePipecatClientTransportState,
  useRTVIClientEvent,
  PipecatClientMicToggle,
  PipecatClientAudio,
} from "@pipecat-ai/client-react";
import { RTVIEvent, TransportStateEnum } from "@pipecat-ai/client-js";
import { Play, StopCircle, Mic, MicOff, Send, Bot, Upload, CheckCircle2, XCircle, Loader2 } from "lucide-react";
import { useRef as useInputRef } from "react";
import { ChatMessage } from "@/types/ChatMessage";
import { ChunkMetadata } from "@/types/Chunk";
import { getId } from "@/utils/chat";
import BotMessageBubble from "./BotMessageBubble";
import UserMessageBubble from "./UserMessageBubble";
import usePipecatChatEvents from "@/hooks/pipecat-chat-events";
import api from "../utils/api";

interface RealTimeChatPanelProps {
  equipmentId?: string;
  onEquipmentChange?: (id: string) => void;
}

function BotAudioPlayer() {
  useRTVIClientEvent(RTVIEvent.TrackStarted, (track, participant) => {
    console.log("[Pipecat TrackStarted]", {
      trackKind: track.kind,
      trackId: track.id,
      participant: participant ? { local: participant.local, name: participant.name } : null,
      trackReadyState: track.readyState,
      isRemoteBot: participant ? !participant.local && participant.name === "Bot" : false,
    });
  });

  useRTVIClientEvent(RTVIEvent.TrackStopped, (track, participant) => {
    console.log("[Pipecat TrackStopped]", {
      trackKind: track.kind,
      trackId: track.id,
      participant: participant ? { local: participant.local, name: participant.name } : null,
    });
  });

  useRTVIClientEvent(RTVIEvent.BotStartedSpeaking, () => {
    console.log("[Pipecat Event] Bot started speaking");
  });

  useRTVIClientEvent(RTVIEvent.BotStoppedSpeaking, () => {
    console.log("[Pipecat Event] Bot stopped speaking");
  });

  useRTVIClientEvent(RTVIEvent.BotOutput, (output) => {
    console.log("[Pipecat BotOutput]", output);
  });

  const client = usePipecatClient();
  useEffect(() => {
    if (!client) return;
    const debugTracks = () => {
      const tracks = client.tracks();
      console.log("[Pipecat Debug Tracks]", tracks);
    };
    debugTracks();
    const id = window.setInterval(debugTracks, 5000);
    return () => window.clearInterval(id);
  }, [client]);

  return <PipecatClientAudio />;
}

export default function RealTimeChatPanel({
  equipmentId,
  onEquipmentChange
}: RealTimeChatPanelProps) {
  const client = usePipecatClient();
  const transportState = usePipecatClientTransportState();

  const [text, setText] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [chunksMetadata, setChunksMetadata] = useState<{ [key: string]: ChunkMetadata }>({});
  const [equipmentList, setEquipmentList] = useState<any[]>([]);
  const [selectedEqId, setSelectedEqId] = useState<string>(equipmentId || "");

  const listRef = useRef<HTMLDivElement>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useInputRef<HTMLInputElement>(null);

  // Upload state
  type UploadStatus = "idle" | "uploading" | "success" | "error";
  const [uploadStatus, setUploadStatus] = useState<UploadStatus>("idle");
  const [uploadMessage, setUploadMessage] = useState("");

  const handleUploadClick = () => {
    if (!selectedEqId) {
      alert("Please select an equipment first");
      return;
    }
    fileInputRef.current?.click();
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file || !selectedEqId) return;

    const formData = new FormData();
    formData.append("files", file);
    formData.append("description", file.name);

    setUploadStatus("uploading");
    setUploadMessage(`Uploading ${file.name}...`);

    try {
      await api.post(`/equipment/${selectedEqId}/documents`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setUploadStatus("success");
      setUploadMessage(`"${file.name}" uploaded!`);
      setTimeout(() => { setUploadStatus("idle"); setUploadMessage(""); }, 4000);
    } catch (err: any) {
      setUploadStatus("error");
      const detail = err?.response?.data?.detail || err?.message || "Upload failed";
      setUploadMessage(detail);
      setTimeout(() => { setUploadStatus("idle"); setUploadMessage(""); }, 5000);
    }

    // Reset file input so the same file can be re-uploaded if needed
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  // Subscribe to Pipecat chat events
  usePipecatChatEvents(setMessages, setChunksMetadata);

  // Load equipment on mount
  useEffect(() => {
    const loadEquipment = async () => {
      try {
        const response = await api.get("/equipment/");
        // Ensure response.data is an array
        const data = Array.isArray(response.data) ? response.data : [];
        setEquipmentList(data);
        if (data.length > 0 && !selectedEqId) {
          const firstItem = data[0];
          setSelectedEqId(firstItem._id);
          onEquipmentChange?.(firstItem._id);
        }
      } catch (error) {
        console.error("Failed to load equipment:", error);
        // Ensure equipmentList is always an array even on error
        setEquipmentList([]);
      }
    };
    loadEquipment();
  }, []);

  // Auto-scroll to bottom
  useEffect(() => {
    if (endRef.current) {
      endRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages]);

  const isConnecting =
    transportState === TransportStateEnum.CONNECTING || transportState === TransportStateEnum.AUTHENTICATING;
  // Check for READY state, but also allow CONNECTED as a fallback
  // Also check if we're in a state where the connection is established (even if not READY yet)
  const isConnected =
    transportState === TransportStateEnum.READY ||
    transportState === TransportStateEnum.CONNECTED;

  // Track if we've ever been connected (to show mic toggle even if state temporarily changes)
  const [hasBeenConnected, setHasBeenConnected] = useState(false);

  useEffect(() => {
    if (isConnected) {
      setHasBeenConnected(true);
    } else if (transportState === TransportStateEnum.DISCONNECTED) {
      setHasBeenConnected(false);
    }
  }, [isConnected, transportState]);

  // Log transport state changes for debugging
  useEffect(() => {
    console.log("Transport state changed:", transportState);
    console.log("isConnecting:", isConnecting, "isConnected:", isConnected);
  }, [transportState, isConnecting, isConnected]);

  useRTVIClientEvent(RTVIEvent.BotReady, () => {
    console.log("✅ Bot is ready - connection established");
  });

  useRTVIClientEvent(RTVIEvent.Ready, () => {
    console.log("✅ Transport is ready");
  });

  useRTVIClientEvent(RTVIEvent.Error, (error: any) => {
    console.error("❌ Connection error:", error);
  });

  useRTVIClientEvent(RTVIEvent.Connected, () => {
    console.log("✅ WebSocket connected");
  });

  useRTVIClientEvent(RTVIEvent.Disconnected, () => {
    console.log("⚠️ WebSocket disconnected");
  });

  const [isActionPending, setIsActionPending] = useState(false);
  const connectTimestampRef = useRef<number>(0);

  const handleConnect = async () => {
    const eqId = selectedEqId || equipmentId;
    if (!eqId) {
      alert("Please select a machine/equipment");
      return;
    }

    if (isConnected || isConnecting || isActionPending) {
      console.log("Client is already connected or connecting.");
      return;
    }

    setIsActionPending(true);
    const endpoint = import.meta.env.VITE_PIPECAT_ENDPOINT || "/stream/connect";

    try {
      console.log("Connecting with equipment_id:", eqId);
      const response = await api.post(endpoint, {
        equipment_id: eqId
      });

      if (!client) {
        throw new Error("Pipecat client not initialized");
      }
      if (!response.data?.ws_url) {
        throw new Error("No ws_url in connection response");
      }

      try {
        console.log("Calling client.connect() with:", response.data);
        connectTimestampRef.current = Date.now();

        // Resume browser audio immediately after a user-driven click so audio isn't blocked by autoplay policies.
        const unlockBotAudio = () => {
          const audio = document.querySelector("audio[autoplay]") as HTMLAudioElement | null;
          if (audio) {
            audio.muted = false;
            audio.volume = 1;
            audio.play().catch(() => undefined);
          }
        };

        unlockBotAudio();
        await client.connect(response.data);
        setTimeout(unlockBotAudio, 250);
      } catch (connectError: any) {
        if (!connectError?.message?.includes("Session ended")) {
          console.error("Connection error:", connectError);
        }
      }
    } catch (error: any) {
      console.error("Failed to connect:", error);
      const errorMessage = error?.response?.data?.detail || error?.message || "Unknown error";
      alert(`Connection Error: ${errorMessage}`);
    } finally {
      setTimeout(() => setIsActionPending(false), 2000);
    }
  };

  const handleDisconnect = async () => {
    // Guard: Prevent disconnect if connection was established less than 3 seconds ago
    const elapsedSinceConnect = Date.now() - connectTimestampRef.current;
    if (elapsedSinceConnect < 3000) {
      console.log(`Prevented accidental disconnect (${elapsedSinceConnect}ms since connect).`);
      return;
    }

    if (isActionPending) return;
    setIsActionPending(true);

    try {
      if (transportState === TransportStateEnum.DISCONNECTED || transportState === TransportStateEnum.DISCONNECTING) {
        setHasBeenConnected(false);
        return;
      }
      console.log("Disconnecting client...");
      setHasBeenConnected(false);
      await client?.disconnect();
    } catch (error: any) {
      setHasBeenConnected(false);
    } finally {
      setTimeout(() => setIsActionPending(false), 1000);
    }
  };

  const handleSendText = async () => {
    const payload = text.trim();
    if (!payload || !client) return;

    await client.sendText(payload);

    setMessages((prev) => [
      ...prev,
      { id: getId(), role: "user", content: payload, timestamp: new Date() },
    ]);
    setText("");
  };

  return (
    <div className="h-full flex flex-col bg-slate-900 text-slate-200">
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-700 bg-slate-800 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-1.5 rounded-lg border bg-slate-700 border-slate-600">
            <Bot className="h-4 w-4 text-slate-200" />
          </div>
          <div className="flex flex-col gap-1">
            <h3 className="text-lg font-semibold text-slate-100">Industrial Bot</h3>
            <p className="text-xs text-slate-400">Live conversation</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {/* Equipment Selector */}
          <select
            value={selectedEqId}
            onChange={(e) => {
              setSelectedEqId(e.target.value);
              onEquipmentChange?.(e.target.value);
            }}
            disabled={isConnected}
            className="px-3 py-1.5 text-sm border border-slate-600 rounded-lg bg-slate-800 text-slate-200 disabled:opacity-50 focus:ring-2 focus:ring-blue-500 outline-none"
          >
            <option value="">Select Equipment</option>
            {Array.isArray(equipmentList) && equipmentList.map((item) => (
              <option key={item._id} value={item._id}>
                {item.name}
              </option>
            ))}
          </select>

          {/* Hidden file input */}
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.txt,.docx,.doc,.csv"
            className="hidden"
            onChange={handleFileChange}
          />

          {/* Upload Button */}
          <button
            onClick={handleUploadClick}
            disabled={!selectedEqId || uploadStatus === "uploading"}
            title={selectedEqId ? "Upload document to selected equipment" : "Select equipment first"}
            className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg border transition-all disabled:opacity-40 disabled:cursor-not-allowed
              ${uploadStatus === "success"
                ? "bg-green-900/30 text-green-400 border-green-800"
                : uploadStatus === "error"
                  ? "bg-red-900/30 text-red-400 border-red-800"
                  : "bg-slate-700 text-slate-200 border-slate-600 hover:bg-slate-600"
              }`}
          >
            {uploadStatus === "uploading" ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : uploadStatus === "success" ? (
              <CheckCircle2 className="h-3.5 w-3.5" />
            ) : uploadStatus === "error" ? (
              <XCircle className="h-3.5 w-3.5" />
            ) : (
              <Upload className="h-3.5 w-3.5" />
            )}
            <span className="max-w-[120px] truncate">
              {uploadStatus === "idle" ? "Upload Doc" : uploadMessage}
            </span>
          </button>

          {/* Mic Toggle - Show when connected or has been connected (to handle state transitions) */}
          {(isConnected || hasBeenConnected) && (
            <PipecatClientMicToggle disabled={!isConnected}>
              {({ disabled, isMicEnabled, onClick }) => (
                <button
                  disabled={disabled}
                  onClick={onClick}
                  className={`px-3 py-1.5 text-xs rounded-lg border transition-all ${isMicEnabled
                    ? "text-green-400 border-green-800 bg-green-900/30"
                    : "text-red-400 border-red-800 bg-red-900/30"
                    } ${disabled ? "opacity-40 cursor-not-allowed" : ""}`}
                  title={isMicEnabled ? "Microphone enabled" : "Microphone disabled"}
                >
                  {isMicEnabled ? <Mic className="h-3.5 w-3.5" /> : <MicOff className="h-3.5 w-3.5" />}
                </button>
              )}
            </PipecatClientMicToggle>
          )}

          {/* Start/Stop Button */}
          <button
            onClick={isConnected ? handleDisconnect : handleConnect}
            disabled={isConnecting || isActionPending || !selectedEqId}
            className={`px-3 py-1.5 text-xs font-medium text-white rounded-lg transition-all disabled:opacity-40 ${isConnected ? "bg-red-600 hover:bg-red-700" : "bg-blue-600 hover:bg-blue-700"
              }`}
          >
            {isConnected ? (
              <>
                <StopCircle className="h-3.5 w-3.5 inline mr-1" />
                Stop
              </>
            ) : (
              <>
                <Play className="h-3.5 w-3.5 inline mr-1" />
                {isConnecting ? "Connecting" : "Start"}
              </>
            )}
          </button>

          {/* Status Badge */}
          <div className={`px-2.5 py-1 text-xs rounded-lg border ${isConnecting
            ? "bg-yellow-900/30 text-yellow-500 border-yellow-800"
            : isConnected
              ? "bg-green-900/30 text-green-500 border-green-800"
              : "bg-slate-800 text-slate-400 border-slate-700"
            }`}>
            <div className="flex items-center gap-1.5">
              <div className={`h-1.5 w-1.5 rounded-full ${isConnecting
                ? "bg-yellow-500 animate-pulse"
                : isConnected
                  ? "bg-green-500 animate-pulse"
                  : "bg-slate-500"
                }`} />
              <span>
                {isConnecting ? "Connecting..." : isConnected ? "Connected" : "Idle"}
              </span>
            </div>
          </div>
        </div>
      </div>

      <BotAudioPlayer />

      {/* Chat Messages */}
      <div
        ref={listRef}
        className="flex-1 min-h-0 overflow-y-auto space-y-4 p-4 bg-slate-900"
      >
        {messages.length === 0 ? (
          <div className="flex h-full items-center justify-center">
            <div className="text-center space-y-4">
              <div className="inline-flex p-4 rounded-full bg-slate-800 border border-slate-700">
                <Bot className="h-8 w-8 text-slate-400" />
              </div>
              <div>
                <p className="text-sm text-slate-200 font-medium">No messages yet</p>
                <p className="text-xs text-slate-500 mt-1">Speak or type to start a conversation</p>
              </div>
            </div>
          </div>
        ) : (
          messages.map((m) => {
            if (m.role === "bot") {
              return (
                <BotMessageBubble
                  key={m.id}
                  message={m}
                  chunksMetadata={chunksMetadata}
                />
              );
            }
            return <UserMessageBubble key={m.id} message={m} />;
          })
        )}
        <div ref={endRef} />
      </div>

      {/* Chat Input */}
      <div className="border-t border-slate-700 bg-slate-800 p-4">
        <div className="flex items-center gap-3 max-w-4xl mx-auto">
          <input
            type="text"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={isConnected ? "Send a message..." : "Connect to send messages"}
            disabled={!isConnected}
            className="flex-1 px-4 py-2.5 text-sm rounded-xl border border-slate-600 bg-slate-700 text-slate-100 placeholder:text-slate-400 focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none disabled:opacity-50"
            onKeyDown={(e) => {
              if (e.key === "Enter" && isConnected && text.trim()) {
                handleSendText();
              }
            }}
          />
          <button
            onClick={handleSendText}
            disabled={!text.trim() || !isConnected}
            className="p-2.5 rounded-xl text-white bg-blue-600 hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}

