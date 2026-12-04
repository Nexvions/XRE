
import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers":
    "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") {
    return new Response("ok", { headers: corsHeaders });
  }

  if (req.method !== "POST") {
    return Response.json(
      { error: "Method not allowed" },
      { status: 405, headers: corsHeaders }
    );
  }

  try {
    const supabaseUrl = Deno.env.get("SUPABASE_URL");
    const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");

    if (!supabaseUrl || !serviceRoleKey) {
      throw new Error("Missing Supabase server environment variables");
    }

    const supabase = createClient(
      supabaseUrl,
      serviceRoleKey
    );

    const body = await req.json();

    const allowedEvents = [
      "download_started",
      "download_completed",
      "download_failed",
    ];

    if (!allowedEvents.includes(body.event_type)) {
      return Response.json(
        { error: "Invalid event type" },
        { status: 400, headers: corsHeaders }
      );
    }

    if (!body.device_id || typeof body.device_id !== "string") {
      return Response.json(
        { error: "Missing device ID" },
        { status: 400, headers: corsHeaders }
      );
    }

    const forwardedFor = req.headers.get("x-forwarded-for");
    const ipAddress =
      req.headers.get("cf-connecting-ip") ||
      forwardedFor?.split(",")[0].trim() ||
      null;

    const userAgent = req.headers.get("user-agent") || null;

    const { error } = await supabase
      .from("activity_logs")
      .insert({
        device_id: body.device_id,
        ip_address: ipAddress,
        user_agent: userAgent,
        event_type: body.event_type,
        repo_name: body.repo_name || null,
        repo_url: body.repo_url || null,
        details: body.details || {},
      });

    if (error) {
      console.error("Database insert error:", error);

      return Response.json(
        { error: "Database insert failed", details: error.message },
        { status: 500, headers: corsHeaders }
      );
    }

    return Response.json(
      { success: true, message: "Activity logged" },
      { status: 200, headers: corsHeaders }
    );

  } catch (error) {
    console.error("Function error:", error);

    return Response.json(
      { error: error instanceof Error ? error.message : "Unknown error" },
      { status: 500, headers: corsHeaders }
    );
  }
});
