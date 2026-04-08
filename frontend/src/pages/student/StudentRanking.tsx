import { useState, useMemo, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Search, Trophy, ArrowLeft, Loader2 } from "lucide-react";
import RankBadge from "../../components/RankBadge";
import PodiumCard from "../../components/PodiumCard";
import { API_BASE_URL } from "@/lib/api";

interface StudentRanking {
  id: number;
  student_code: string;
  full_name: string;
  class_code: string | null;
  cohort_code: string;
  major_name: string;
  gpa_10: number;
  gpa_4: number;
  total_credits_earned: number;
  current_semester: number;
  rank: number;
  avatar_url: string;
}

interface RankingResponse {
  total: number;
  students: StudentRanking[];
}

interface Term {
  id: number;
  code: string;
  name: string;
  semester: number;
  academic_year: string;
}

const StudentRankingPage = () => {
  const navigate = useNavigate();
  const [students, setStudents] = useState<StudentRanking[]>([]);
  const [terms, setTerms] = useState<Term[]>([]);
  const [selectedTermId, setSelectedTermId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [cohortCode, setCohortCode] = useState<string>("K16");

  // Fetch student profile to get cohort code
  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const token = localStorage.getItem("access_token");
        if (!token) {
          navigate("/login");
          return;
        }

        const response = await fetch(`${API_BASE_URL}/students/profile`, {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (!response.ok) throw new Error("Failed to fetch profile");

        const profile = await response.json();
        setCohortCode(profile.cohort_code || "K16");
      } catch (err) {
        console.error("Error fetching profile:", err);
        // Default to K16 if error
        setCohortCode("K16");
      }
    };

    fetchProfile();
  }, [navigate]);

  // Fetch available terms
  useEffect(() => {
    const fetchTerms = async () => {
      try {
        const token = localStorage.getItem("access_token");
        if (!token) return;

        const response = await fetch(`${API_BASE_URL}/students/terms`, {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        });

        if (response.ok) {
          const data = await response.json();
          setTerms(data);
        }
      } catch (err) {
        console.error("Error fetching terms:", err);
      }
    };

    fetchTerms();
  }, []);

  // Fetch ranking data
  useEffect(() => {
    if (!cohortCode) return;

    const fetchRanking = async () => {
      setLoading(true);
      setError(null);

      try {
        const token = localStorage.getItem("access_token");
        if (!token) {
          navigate("/login");
          return;
        }

        const termParam = selectedTermId ? `&term_id=${selectedTermId}` : '';
        const response = await fetch(
          `${API_BASE_URL}/students/ranking?cohort_code=${cohortCode}&limit=100${termParam}`,
          {
            headers: {
              Authorization: `Bearer ${token}`,
            },
          }
        );

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data: RankingResponse = await response.json();
        setStudents(data.students);
      } catch (err) {
        console.error("Error fetching ranking:", err);
        setError("Không thể tải bảng xếp hạng. Vui lòng thử lại sau.");
      } finally {
        setLoading(false);
      }
    };

    fetchRanking();
  }, [cohortCode, selectedTermId, navigate]);

  const filtered = useMemo(() => {
    if (!search) return students;
    const q = search.toLowerCase();
    return students.filter(
      (s) =>
        s.full_name.toLowerCase().includes(q) ||
        s.student_code.toLowerCase().includes(q)
    );
  }, [students, search]);

  const top3 = students.slice(0, 3);

  if (loading) {
    return (
      <div className="dark min-h-screen bg-background flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="w-10 h-10 animate-spin text-primary" />
          <p className="text-muted-foreground font-body">Đang tải bảng xếp hạng...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="dark min-h-screen bg-background flex items-center justify-center">
        <div className="text-center">
          <p className="text-destructive font-body mb-4">{error}</p>
          <button
            onClick={() => window.location.reload()}
            className="px-4 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90"
          >
            Thử lại
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="dark min-h-screen bg-background pb-16">
      {/* Header */}
      <header className="text-center pt-6 pb-4 px-4 border-b border-border/30">
        <div className="flex items-center justify-center gap-2 mb-4 relative">
          <button
            onClick={() => navigate("/student/dashboard")}
            className="absolute left-4 top-0 p-2 rounded-full bg-secondary/30 hover:bg-secondary/60 transition-colors border border-border/40"
          >
            <ArrowLeft className="w-5 h-5 text-foreground" />
          </button>
          <Trophy className="w-8 h-8 text-gold" />
          <h1 className="font-display text-3xl md:text-4xl font-black tracking-wider text-foreground">
            BẢNG XẾP HẠNG SINH VIÊN
          </h1>
          <Trophy className="w-8 h-8 text-gold" />
        </div>
        <p className="text-muted-foreground font-body text-lg">
          Khoa Công Nghệ Thông Tin — {cohortCode} — {selectedTermId ? terms.find(t => t.id === selectedTermId)?.name || "Xếp hạng theo từng kỳ" : "GPA tổng hợp"}
        </p>
      </header>

      {/* Term Selector */}
      <div className="flex justify-center mb-8 px-4 pt-6">
        <select
          value={selectedTermId || ""}
          onChange={(e) => setSelectedTermId(e.target.value ? parseInt(e.target.value) : null)}
          className="px-6 py-2.5 bg-card border border-border rounded-lg font-body text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary shadow-lg"
        >
          <option value="">Tất cả (GPA tổng hợp)</option>
          {terms.map((term) => (
            <option key={term.id} value={term.id}>
              {term.name}
            </option>
          ))}
        </select>
      </div>

      {/* Podium */}
      <div className="flex items-end justify-center gap-4 md:gap-8 mb-12 px-4 mt-8">
        {/* 2nd place */}
        {top3[1] && (
          <PodiumCard 
            rank={2} 
            name={top3[1].full_name} 
            gpa={top3[1].gpa_4} 
            avatar={top3[1].avatar_url} 
          />
        )}
        {/* 1st place */}
        {top3[0] && (
          <PodiumCard 
            rank={1} 
            name={top3[0].full_name} 
            gpa={top3[0].gpa_4} 
            avatar={top3[0].avatar_url} 
          />
        )}
        {/* 3rd place */}
        {top3[2] && (
          <PodiumCard 
            rank={3} 
            name={top3[2].full_name} 
            gpa={top3[2].gpa_4} 
            avatar={top3[2].avatar_url} 
          />
        )}
      </div>

      {/* Search & Table */}
      <div className="max-w-4xl mx-auto px-4 pb-16">
        <div className="relative mb-6">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <input
            placeholder="Tìm kiếm theo tên hoặc mã sinh viên..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-3 bg-card border border-border rounded-lg font-body text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary shadow-lg"
          />
        </div>

        <div className="rounded-xl border border-border overflow-hidden bg-card shadow-xl">
          <table className="w-full">
            <thead>
              <tr className="border-b border-border bg-secondary/50">
                <th className="px-4 py-3 text-left font-display text-xs tracking-wider text-muted-foreground">RANK</th>
                <th className="px-4 py-3 text-left font-display text-xs tracking-wider text-muted-foreground">STUDENT ID</th>
                <th className="px-4 py-3 text-left font-display text-xs tracking-wider text-muted-foreground">NAME</th>
                <th className="px-4 py-3 text-left font-display text-xs tracking-wider text-muted-foreground hidden sm:table-cell">CLASS</th>
                <th className="px-4 py-3 text-right font-display text-xs tracking-wider text-muted-foreground">GPA (4.0)</th>
              </tr>
            </thead>
            <tbody>
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-muted-foreground font-body">
                    Không tìm thấy sinh viên nào
                  </td>
                </tr>
              ) : (
                filtered.map((student) => {
                  const globalRank = student.rank;
                  const isTop10 = globalRank <= 10;
                  const isTop3 = globalRank <= 3;

                  const rankColor =
                    globalRank === 1 ? "text-gold" :
                    globalRank === 2 ? "text-silver" :
                    globalRank === 3 ? "text-bronze" :
                    isTop10 ? "text-primary" : "text-muted-foreground";

                  return (
                    <tr
                      key={student.id}
                      className={`border-b border-border/50 transition-colors hover:bg-accent/50 ${
                        isTop10 ? "bg-rank-highlight/50" : ""
                      }`}
                      style={{
                        animation: `fade-in 0.3s ease-out ${globalRank * 0.03}s both`,
                      }}
                    >
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          {isTop3 && (
                            <RankBadge rank={globalRank as 1 | 2 | 3} size={38} />
                          )}
                          <span className={`font-display font-bold text-sm ${rankColor}`}>
                            #{globalRank}
                          </span>
                        </div>
                      </td>
                      <td className="px-4 py-3 font-body text-sm text-muted-foreground">
                        {student.student_code}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-3">
                          <img
                            src={student.avatar_url}
                            alt={student.full_name}
                            className="w-8 h-8 rounded-full bg-secondary"
                          />
                          <span className={`font-body font-semibold text-sm ${isTop3 ? rankColor : "text-foreground"}`}>
                            {student.full_name}
                          </span>
                        </div>
                      </td>
                      <td className="px-4 py-3 font-body text-sm text-muted-foreground hidden sm:table-cell">
                        {student.class_code || student.cohort_code + " - " + student.major_name}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <span className={`font-display font-bold text-sm ${rankColor}`}>
                          {student.gpa_4.toFixed(2)}
                        </span>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default StudentRankingPage;
