import React, { useState } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Loader2, Stethoscope, ClipboardList } from "lucide-react";
import { motion } from "framer-motion";

export default function App() {
  const [loading, setLoading] = useState(false);
  const [encounterText, setEncounterText] = useState("");
  const [codes, setCodes] = useState([]);
  const [rawAnswer, setRawAnswer] = useState("");
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!encounterText.trim()) {
      return;
    }

    setLoading(true);
    setError("");
    setRawAnswer("");

    try {
      const response = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: encounterText }),
      });

      if (!response.ok) {
        const detail = await response.text();
        throw new Error(detail || "Request failed");
      }

      const data = await response.json();
      setCodes(Array.isArray(data.codes) ? data.codes : []);
      setRawAnswer(data.raw || "");
    } catch (err) {
      setCodes([]);
      setRawAnswer("");
      setError(err.message || "Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-blue-50 to-white p-6">
      <div className="max-w-2xl mx-auto space-y-6">
        <motion.div
          className="flex items-center gap-3"
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <Stethoscope className="text-blue-600" size={32} />
          <h1 className="text-2xl font-bold text-gray-800">
            CPT Coding Assistant
          </h1>
        </motion.div>

        <Card className="shadow-xl rounded-2xl border-blue-100">
          <CardContent className="p-6 space-y-4">
            <form onSubmit={handleSubmit} className="space-y-4">
              <Textarea
                placeholder="Enter patient encounter details..."
                className="min-h-[300px] rounded-xl border-gray-300"
                value={encounterText}
                onChange={(e) => setEncounterText(e.target.value)}
              />
              <Button
                type="submit"
                disabled={loading || !encounterText.trim()}
                className="w-full bg-blue-600 hover:bg-blue-700 text-white"
              >
                {loading ? (
                  <Loader2 className="h-5 w-5 animate-spin mx-auto" />
                ) : (
                  "Generate Codes"
                )}
              </Button>
            </form>
          </CardContent>
        </Card>

        {error && (
          <Card className="border-red-200 shadow-md rounded-2xl">
            <CardContent className="p-4 text-sm text-red-700">{error}</CardContent>
          </Card>
        )}

        <motion.div
          className="space-y-4"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.3 }}
        >
          {!loading && codes.length === 0 && rawAnswer && (
            <Card className="border-slate-200 shadow-md rounded-2xl">
              <CardContent className="p-4 text-sm text-gray-700 whitespace-pre-wrap">
                {rawAnswer}
              </CardContent>
            </Card>
          )}

          {codes.map((c) => (
            <Card
              key={`${c.code}-${c.desc}`}
              className="border-green-100 shadow-md rounded-2xl"
            >
              <CardContent className="flex items-start gap-4 p-4">
                <ClipboardList className="text-green-600 mt-1" />
                <div>
                  <h2 className="text-lg font-semibold text-gray-800">
                    {c.code}
                  </h2>
                  <p className="text-gray-600 text-sm">{c.desc}</p>
                </div>
              </CardContent>
            </Card>
          ))}
        </motion.div>
      </div>
    </div>
  );
}
