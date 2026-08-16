import { useCallback, useRef, useEffect } from "react";
import { ChatMessage } from "@/types/ChatMessage";
import { ChunkMetadata } from "@/types/Chunk";
import { getTextFromPayload, getId } from "@/utils/chat";
import { RTVIEvent } from "@pipecat-ai/client-js";
import { useRTVIClientEvent, usePipecatClient } from "@pipecat-ai/client-react";

export default function usePipecatChatEvents(
  setMessages: React.Dispatch<React.SetStateAction<ChatMessage[]>>,
  setChunksMetadata: React.Dispatch<React.SetStateAction<{ [key: string]: ChunkMetadata }>>,
) {
  const client = usePipecatClient();
  const currentStreamingBotMessageIdRef = useRef<string | null>(null);
  const pendingCitationsRef = useRef<ChunkMetadata[]>([]);

  const normalizeText = (value: string) => value.replace(/\s+/g, " ").trim().toLowerCase();

  const isGreetingOrSocialText = (text: string) => {
    const normalized = normalizeText(text);
    if (!normalized) return true;

    return [
      /^hi\b/, /^hello\b/, /^hey\b/, /^good morning\b/, /^good afternoon\b/, /^good evening\b/,
      /can you hear me/i,
      /do you hear me/i,
      /hear me/i,
      /thank you/i,
    ].some((pattern) => pattern.test(normalized));
  };

  const isInternalToolText = (text: string) => {
    const normalized = normalizeText(text);
    if (!normalized) return false;

    const hasToolMarker = normalized.includes("function=") || normalized.includes("search_knowledge_base");
    const hasJsonLikeShape = normalized.includes("{") && normalized.includes("query");
    return hasToolMarker || hasJsonLikeShape;
  };

  // Stable refs for state setters to prevent any stale closure
  const setMessagesRef = useRef(setMessages);
  setMessagesRef.current = setMessages;

  const setChunksMetadataRef = useRef(setChunksMetadata);
  setChunksMetadataRef.current = setChunksMetadata;

  // Stable User Transcript Handler
  const handleUserTranscript = useCallback((data: any) => {
    console.log("[RTVI Event] UserTranscript received:", data);
    const content = getTextFromPayload(data).trim();
    const isFinal = data?.final !== false;
    const userId = data?.user_id || "user";
    if (!content || isGreetingOrSocialText(content) || isInternalToolText(content)) return;

    setMessagesRef.current((prev) => {
      const next = [...prev];
      const streamingMsgIndex = next
        .slice()
        .reverse()
        .findIndex((m) => m.role === "user" && m.user_id === userId && m.streaming);
      const streamingIndex = streamingMsgIndex >= 0 ? next.length - 1 - streamingMsgIndex : -1;

      if (streamingIndex >= 0) {
        next[streamingIndex] = {
          ...next[streamingIndex],
          content,
          streaming: !isFinal,
          timestamp: !isFinal ? next[streamingIndex].timestamp : new Date(),
          user_id: userId,
        };
        return next;
      }

      next.push({
        id: getId(),
        role: "user",
        content,
        streaming: !isFinal,
        timestamp: new Date(),
        user_id: userId,
      });
      return next;
    });
  }, []);

  // Stable Bot Text Handler
  const handleBotTextData = useCallback((data: any, source: string) => {
    console.log(`[RTVI Event] ${source} received:`, data);
    const token = getTextFromPayload(data);
    if (!token || isGreetingOrSocialText(token) || isInternalToolText(token)) return;

    setMessagesRef.current((prev) => {
      const next = [...prev];
      const lastBotMsgIndex = next
        .slice()
        .reverse()
        .findIndex((m) => m.role === "bot");
      const actualIndex = lastBotMsgIndex >= 0 ? next.length - 1 - lastBotMsgIndex : -1;

      if (actualIndex >= 0 && next[actualIndex].streaming) {
        next[actualIndex] = {
          ...next[actualIndex],
          content: next[actualIndex].content + token,
        };
      } else {
        const newMessageId = getId();
        const citations = pendingCitationsRef.current;

        next.push({
          id: newMessageId,
          role: "bot",
          content: token,
          streaming: true,
          timestamp: new Date(),
          citations: citations.length > 0 ? citations : undefined,
        });
        currentStreamingBotMessageIdRef.current = newMessageId;
      }
      return next;
    });
  }, []);

  // Stable Bot LLM Stopped Handler
  const handleBotLlmStopped = useCallback(() => {
    console.log("[RTVI Event] BotLlmStopped received");
    setMessagesRef.current((prev) => {
      const next = [...prev];
      const lastBotMsgIndex = next
        .slice()
        .reverse()
        .findIndex((m) => m.role === "bot");
      const actualIndex = lastBotMsgIndex >= 0 ? next.length - 1 - lastBotMsgIndex : -1;

      if (actualIndex >= 0 && next[actualIndex].streaming) {
        next[actualIndex] = {
          ...next[actualIndex],
          streaming: false,
          timestamp: next[actualIndex].timestamp || new Date(),
        };
      }
      currentStreamingBotMessageIdRef.current = null;
      pendingCitationsRef.current = [];
      return next;
    });
  }, []);

  // Stable Server Message Handler
  const handleServerMessage = useCallback((data: any) => {
    console.log("[RTVI Event] ServerMessage received:", data);
    const msgData = data?.data || data;
    if (msgData?.type === "search_knowledge_base") {
      setChunksMetadataRef.current((prev) => ({
        ...prev,
        ...msgData.chunks?.reduce((acc: any, chunk: any) => {
          acc[chunk.metadata.chunk_id] = chunk.metadata;
          return acc;
        }, {}) || {},
      }));
      pendingCitationsRef.current = msgData.chunks?.map((c: any) => c.metadata) || [];
    }
  }, []);

  // Subscribe via useRTVIClientEvent (React context hooks with stable callback refs)
  // IMPORTANT: Only subscribe to BotLlmText to avoid duplicate text streaming
  useRTVIClientEvent(RTVIEvent.UserTranscript, handleUserTranscript);
  useRTVIClientEvent(RTVIEvent.BotLlmText, (d: any) => handleBotTextData(d, "useRTVIClientEvent(BotLlmText)"));
  useRTVIClientEvent(RTVIEvent.BotLlmStopped, handleBotLlmStopped);
  useRTVIClientEvent(RTVIEvent.ServerMessage, handleServerMessage);

  // Use only useRTVIClientEvent (React context hooks) - no fallback needed
  // The useRTVIClientEvent hooks properly handle all event subscription patterns
}
