import React from "react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Mic,
  FileText,
  Brain,
  ShieldCheck,
  Zap,
  Clock,
  Users,
  Activity,
  Stethoscope,
  ArrowRight,
  CheckCircle2,
  AlertTriangle,
  Heart,
  Globe,
} from "lucide-react";

const HERO_BG = "https://images.pexels.com/photos/25626587/pexels-photo-25626587.jpeg";
const DOCTOR_IMAGE = "https://images.unsplash.com/photo-1706065264583-55f1a8549769?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2NzR8MHwxfHNlYXJjaHwxfHxkb2N0b3IlMjB1c2luZyUyMHRhYmxldCUyMG1vZGVybiUyMGhvc3BpdGFsfGVufDB8fHxibHVlfDE3NjY0NzQ4MTN8MA&ixlib=rb-4.1.0&q=85";

const crisisStats = [
  { value: "2:1", label: "Time Ratio", desc: "2 hours paperwork per 1 hour patient care", icon: Clock },
  { value: "62%", label: "Burnout Rate", desc: "Physicians experiencing burnout from admin work", icon: AlertTriangle },
  { value: "1:1,456", label: "Doctor-Patient", desc: "Ratio in India vs WHO 1:1,000", icon: Users },
  { value: "$4.6B", label: "Annual Cost", desc: "Of physician burnout in US healthcare", icon: Activity },
];

const solutionFeatures = [
  { icon: Mic, title: "Smart Recording", desc: "Browser-based audio capture with real-time waveform" },
  { icon: FileText, title: "Auto SOAP Notes", desc: "Structured clinical documentation in seconds" },
  { icon: Brain, title: "AI Diagnosis", desc: "Differential diagnosis with confidence scores" },
  { icon: ShieldCheck, title: "Drug Alerts", desc: "Real-time drug interaction warnings" },
  { icon: Globe, title: "Multilingual", desc: "English & Hindi with medical terminology" },
  { icon: Zap, title: "Instant Results", desc: "Process entire consultations in under a minute" },
];

const impactMetrics = [
  { value: "15-20", unit: "min", label: "Saved per patient" },
  { value: "95%+", unit: "", label: "Documentation accuracy" },
  { value: "+40%", unit: "", label: "Patient capacity increase" },
  { value: "240K", unit: "+", label: "Virtual doctors at scale" },
];

const team = [
  { name: "Sangam Nirala", role: "Team Lead / AI Engineer" },
  { name: "Aman Shaikh", role: "Backend Developer" },
  { name: "Rachit Dev", role: "Frontend Developer" },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      {/* Navigation */}
      <nav className="fixed top-0 left-0 right-0 z-50 glass border-b border-slate-200/50 dark:border-slate-800/50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500 to-teal-500 flex items-center justify-center">
                <Stethoscope className="w-5 h-5 text-white" />
              </div>
              <div>
                <span className="text-lg font-bold text-slate-900 dark:text-white">MediScribe</span>
                <span className="text-lg font-bold text-cyan-500"> AI</span>
              </div>
            </div>
            <div className="flex items-center gap-4">
              <span className="badge-powered hidden sm:inline-flex">
                <Zap className="w-4 h-4" />
                Powered by Google Gemini API
              </span>
              <Link to="/dashboard">
                <Button data-testid="get-started-nav" className="bg-gradient-to-r from-cyan-500 to-teal-500 hover:from-cyan-400 hover:to-teal-400 text-white font-semibold btn-glow">
                  Get Started
                  <ArrowRight className="w-4 h-4 ml-2" />
                </Button>
              </Link>
            </div>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="hero-section pt-24" data-testid="hero-section">
        <div className="hero-bg" style={{ backgroundImage: `url(${HERO_BG})` }} />
        <div className="hero-gradient" />
        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            <div className="page-enter">
              <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-cyan-500/10 border border-cyan-500/20 mb-6">
                <Heart className="w-4 h-4 text-cyan-500" />
                <span className="text-sm font-medium text-cyan-700 dark:text-cyan-400">MediAI Squad | IIT Bombay</span>
              </div>
              <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold text-slate-900 dark:text-white mb-6 leading-tight">
                Your Intelligent
                <span className="gradient-text"> Clinical Co-Pilot</span>
              </h1>
              <p className="text-lg sm:text-xl text-slate-600 dark:text-slate-400 mb-8 leading-relaxed">
                Giving doctors their time back, one conversation at a time. 
                AI-powered medical documentation & clinical decision support.
              </p>
              <div className="flex flex-col sm:flex-row gap-4">
                <Link to="/dashboard">
                  <Button data-testid="start-documenting-btn" size="lg" className="bg-gradient-to-r from-cyan-500 to-teal-500 hover:from-cyan-400 hover:to-teal-400 text-white font-bold text-lg px-8 btn-glow w-full sm:w-auto">
                    <Mic className="w-5 h-5 mr-2" />
                    Start Documenting
                  </Button>
                </Link>
                <Button data-testid="see-demo-btn" variant="outline" size="lg" className="border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-lg px-8">
                  See Demo
                </Button>
              </div>
            </div>
            <div className="relative page-enter stagger-2 hidden lg:block">
              <div className="relative rounded-2xl overflow-hidden shadow-2xl">
                <img src={DOCTOR_IMAGE} alt="Doctor using tablet" className="w-full h-auto" />
                <div className="absolute inset-0 bg-gradient-to-t from-slate-900/60 to-transparent" />
                <div className="absolute bottom-6 left-6 right-6">
                  <div className="glass rounded-xl p-4">
                    <div className="flex items-center gap-3">
                      <div className="status-dot success" />
                      <span className="text-sm font-medium text-slate-700 dark:text-slate-200">AI Processing Active</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Crisis Section */}
      <section className="py-20 bg-slate-900" data-testid="crisis-section">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <span className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-red-500/10 border border-red-500/20 mb-4">
              <AlertTriangle className="w-4 h-4 text-red-500" />
              <span className="text-sm font-medium text-red-400">The Documentation Crisis</span>
            </span>
            <h2 className="text-3xl sm:text-4xl font-bold text-white mb-4">Healthcare is Drowning in Paperwork</h2>
            <p className="text-lg text-slate-400 max-w-2xl mx-auto">
              80,000+ preventable deaths annually from documentation errors. Physicians are leaving the profession.
            </p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {crisisStats.map((stat, i) => (
              <Card key={i} className="bg-slate-800/50 border-slate-700 card-hover" data-testid={`crisis-stat-${i}`}>
                <CardContent className="p-6">
                  <stat.icon className="w-8 h-8 text-red-400 mb-4" />
                  <div className="text-3xl font-bold text-white mb-1">{stat.value}</div>
                  <div className="text-sm font-semibold text-slate-300 mb-2">{stat.label}</div>
                  <p className="text-sm text-slate-500">{stat.desc}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Solution Section */}
      <section className="py-20 bg-white dark:bg-slate-950" data-testid="solution-section">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <span className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-cyan-500/10 border border-cyan-500/20 mb-4">
              <Brain className="w-4 h-4 text-cyan-500" />
              <span className="text-sm font-medium text-cyan-700 dark:text-cyan-400">The Solution</span>
            </span>
            <h2 className="text-3xl sm:text-4xl font-bold text-slate-900 dark:text-white mb-4">MediScribe AI Workflow</h2>
            <p className="text-lg text-slate-600 dark:text-slate-400 max-w-2xl mx-auto">
              Listen → Analyze → Generate. Transform medical conversations into comprehensive documentation.
            </p>
          </div>
          
          {/* Workflow Steps */}
          <div className="flex flex-col md:flex-row items-center justify-center gap-4 mb-16">
            {[
              { step: "1", title: "LISTEN", desc: "Record or upload audio", icon: Mic },
              { step: "2", title: "ANALYZE", desc: "AI extracts insights", icon: Brain },
              { step: "3", title: "GENERATE", desc: "Get documentation", icon: FileText },
            ].map((item, i) => (
              <React.Fragment key={i}>
                <div className="flex flex-col items-center p-6 rounded-2xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 w-full md:w-64" data-testid={`workflow-step-${i}`}>
                  <div className="w-16 h-16 rounded-full bg-gradient-to-br from-cyan-500 to-teal-500 flex items-center justify-center mb-4">
                    <item.icon className="w-8 h-8 text-white" />
                  </div>
                  <span className="text-xs font-bold text-cyan-500 mb-1">STEP {item.step}</span>
                  <span className="text-lg font-bold text-slate-900 dark:text-white mb-1">{item.title}</span>
                  <span className="text-sm text-slate-500">{item.desc}</span>
                </div>
                {i < 2 && <ArrowRight className="w-8 h-8 text-slate-300 dark:text-slate-700 hidden md:block rotate-0 md:rotate-0" />}
              </React.Fragment>
            ))}
          </div>

          {/* Features Grid */}
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {solutionFeatures.map((feature, i) => (
              <Card key={i} className="border-slate-200 dark:border-slate-800 card-hover" data-testid={`feature-${i}`}>
                <CardContent className="p-6">
                  <div className="feature-icon mb-4">
                    <feature.icon className="w-6 h-6" />
                  </div>
                  <h3 className="text-lg font-bold text-slate-900 dark:text-white mb-2">{feature.title}</h3>
                  <p className="text-sm text-slate-600 dark:text-slate-400">{feature.desc}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Impact Section */}
      <section className="py-20 bg-gradient-to-br from-slate-900 to-slate-800" data-testid="impact-section">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-3xl sm:text-4xl font-bold text-white mb-4">Real Impact, Real Results</h2>
            <p className="text-lg text-slate-400 max-w-2xl mx-auto">
              Projected outcomes based on pilot testing and healthcare industry benchmarks.
            </p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-8">
            {impactMetrics.map((metric, i) => (
              <div key={i} className="text-center" data-testid={`impact-metric-${i}`}>
                <div className="text-5xl font-extrabold text-white mb-2">
                  {metric.value}
                  <span className="text-cyan-400">{metric.unit}</span>
                </div>
                <div className="text-slate-400">{metric.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Team Section */}
      <section className="py-20 bg-white dark:bg-slate-950" data-testid="team-section">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-3xl sm:text-4xl font-bold text-slate-900 dark:text-white mb-4">Meet the Team</h2>
            <p className="text-lg text-slate-600 dark:text-slate-400">
              MediAI Squad from Indian Institute of Technology Bombay
            </p>
          </div>
          <div className="grid sm:grid-cols-3 gap-8 max-w-3xl mx-auto">
            {team.map((member, i) => (
              <div key={i} className="team-card text-center" data-testid={`team-member-${i}`}>
                <div className="w-20 h-20 rounded-full bg-gradient-to-br from-cyan-500 to-teal-500 mx-auto mb-4 flex items-center justify-center">
                  <span className="text-2xl font-bold text-white">{member.name[0]}</span>
                </div>
                <h3 className="font-bold text-slate-900 dark:text-white mb-1">{member.name}</h3>
                <p className="text-sm text-slate-500">{member.role}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 bg-slate-900" data-testid="cta-section">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-3xl sm:text-4xl font-bold text-white mb-6">
            Ready to Transform Your Clinical Workflow?
          </h2>
          <p className="text-lg text-slate-400 mb-8">
            Start using MediScribe AI today and give your patients the attention they deserve.
          </p>
          <Link to="/dashboard">
            <Button data-testid="start-free-btn" size="lg" className="bg-gradient-to-r from-cyan-500 to-teal-500 hover:from-cyan-400 hover:to-teal-400 text-white font-bold text-lg px-12 btn-glow">
              <Mic className="w-5 h-5 mr-2" />
              Start Free
            </Button>
          </Link>
          <div className="flex items-center justify-center gap-8 mt-12 text-slate-500">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5 text-teal-500" />
              <span>No credit card required</span>
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5 text-teal-500" />
              <span>HIPAA compliant</span>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 bg-slate-950 border-t border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-cyan-500 to-teal-500 flex items-center justify-center">
                <Stethoscope className="w-4 h-4 text-white" />
              </div>
              <span className="text-slate-400">© 2025 MediScribe AI. All rights reserved.</span>
            </div>
            <div className="badge-powered">
              <Zap className="w-4 h-4" />
              Powered by Google Gemini API
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
