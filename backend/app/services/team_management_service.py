"""
Team Management Service
Algorithms and tools for team-based project courses
"""

import logging
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import json
import random

from app.models.team import Team, TeamMember, TeamActivity, TeamStatus, TeamRole, ContributionLevel
from app.models.student import Student
from app.models.academic import CourseSection

logger = logging.getLogger(__name__)


class TeamFormationAlgorithm:
    """
    Auto-form balanced teams based on various criteria
    """
    
    @staticmethod
    def form_balanced_teams(
        db: Session,
        section_id: int,
        team_size: int = 4,
        strategy: str = "balanced_gpa"
    ) -> Dict:
        """
        Form balanced teams for a course section
        
        Strategies:
        - balanced_gpa: Balance teams by GPA
        - random: Random assignment
        - skill_diverse: Mix students with different skill levels
        
        Args:
            db: Database session
            section_id: Course section ID
            team_size: Desired team size (3-5)
            strategy: Formation strategy
        
        Returns:
            Dict with created teams
        """
        logger.info(f"[form_balanced_teams] section_id={section_id}, size={team_size}, strategy={strategy}")
        
        try:
            # Get all enrolled students in this section
            from app.models.student import Enrollment
            enrollments = db.query(Enrollment).filter(
                Enrollment.section_id == section_id,
                Enrollment.status == "enrolled"
            ).all()
            
            if not enrollments:
                return {
                    "success": False,
                    "error": "No students enrolled in this section"
                }
            
            students = [e.student for e in enrollments]
            
            # Check if students already have teams
            existing_members = db.query(TeamMember).join(Team).filter(
                Team.section_id == section_id,
                TeamMember.left_at.is_(None)
            ).all()
            
            existing_student_ids = {m.student_id for m in existing_members}
            available_students = [s for s in students if s.id not in existing_student_ids]
            
            if not available_students:
                return {
                    "success": False,
                    "error": "All students already have teams"
                }
            
            # Form teams based on strategy
            if strategy == "balanced_gpa":
                teams_data = TeamFormationAlgorithm._balanced_gpa_strategy(
                    available_students, team_size
                )
            elif strategy == "random":
                teams_data = TeamFormationAlgorithm._random_strategy(
                    available_students, team_size
                )
            elif strategy == "skill_diverse":
                teams_data = TeamFormationAlgorithm._skill_diverse_strategy(
                    available_students, team_size, db
                )
            else:
                return {
                    "success": False,
                    "error": f"Unknown strategy: {strategy}"
                }
            
            # Create teams in database
            created_teams = []
            for idx, team_students in enumerate(teams_data, 1):
                team = Team(
                    name=f"Team {idx}",
                    section_id=section_id,
                    status=TeamStatus.FORMING,
                    min_members=max(1, team_size - 1),
                    max_members=team_size + 1,
                    formed_by="agent",
                    formation_criteria=json.dumps({
                        "strategy": strategy,
                        "team_size": team_size
                    })
                )
                db.add(team)
                db.flush()  # Get team.id
                
                # Add members
                for student in team_students:
                    member = TeamMember(
                        team_id=team.id,
                        student_id=student.id,
                        role=TeamRole.MEMBER
                    )
                    db.add(member)
                
                created_teams.append({
                    "team_id": team.id,
                    "team_name": team.name,
                    "members": [
                        {
                            "student_id": s.id,
                            "student_name": s.user.full_name if s.user else "Unknown",
                            "gpa": s.gpa_10
                        }
                        for s in team_students
                    ]
                })
            
            db.commit()
            
            return {
                "success": True,
                "teams_created": len(created_teams),
                "teams": created_teams,
                "strategy_used": strategy,
                "message": f"✅ Đã tạo {len(created_teams)} nhóm với {len(available_students)} sinh viên"
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"[form_balanced_teams] Error: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    @staticmethod
    def _balanced_gpa_strategy(students: List[Student], team_size: int) -> List[List[Student]]:
        """
        Balance teams by GPA - mix high and low GPA students
        """
        # Sort by GPA descending
        sorted_students = sorted(students, key=lambda s: s.gpa_10 or 0, reverse=True)
        
        num_teams = (len(sorted_students) + team_size - 1) // team_size
        teams = [[] for _ in range(num_teams)]
        
        # Snake draft: High GPA students distributed evenly
        for idx, student in enumerate(sorted_students):
            team_idx = idx % num_teams
            if (idx // num_teams) % 2 == 1:
                # Reverse direction on odd rounds
                team_idx = num_teams - 1 - team_idx
            teams[team_idx].append(student)
        
        return teams
    
    @staticmethod
    def _random_strategy(students: List[Student], team_size: int) -> List[List[Student]]:
        """
        Random team assignment
        """
        shuffled = students.copy()
        random.shuffle(shuffled)
        
        num_teams = (len(shuffled) + team_size - 1) // team_size
        teams = [[] for _ in range(num_teams)]
        
        for idx, student in enumerate(shuffled):
            team_idx = idx % num_teams
            teams[team_idx].append(student)
        
        return teams
    
    @staticmethod
    def _skill_diverse_strategy(
        students: List[Student], 
        team_size: int, 
        db: Session
    ) -> List[List[Student]]:
        """
        Mix students with different skill levels (based on past grades)
        """
        # Calculate skill levels based on average grades
        student_skills = []
        for student in students:
            avg_grade = student.gpa_10 or 5.0
            # Categorize: high (>8), medium (6-8), low (<6)
            if avg_grade >= 8.0:
                skill_level = "high"
            elif avg_grade >= 6.0:
                skill_level = "medium"
            else:
                skill_level = "low"
            
            student_skills.append({
                "student": student,
                "skill_level": skill_level,
                "avg_grade": avg_grade
            })
        
        # Group by skill level
        high_skill = [s for s in student_skills if s["skill_level"] == "high"]
        medium_skill = [s for s in student_skills if s["skill_level"] == "medium"]
        low_skill = [s for s in student_skills if s["skill_level"] == "low"]
        
        # Form teams with mix of skill levels
        num_teams = (len(students) + team_size - 1) // team_size
        teams = [[] for _ in range(num_teams)]
        
        # Distribute evenly
        all_students = high_skill + medium_skill + low_skill
        for idx, student_data in enumerate(all_students):
            team_idx = idx % num_teams
            teams[team_idx].append(student_data["student"])
        
        return teams


class TeamManagementService:
    """
    Service for managing teams and tracking contributions
    """
    
    @staticmethod
    def create_team(
        db: Session,
        section_id: int,
        name: str,
        member_ids: List[int],
        project_title: Optional[str] = None
    ) -> Dict:
        """
        Manually create a team
        
        Args:
            db: Database session
            section_id: Course section ID
            name: Team name
            member_ids: List of student IDs
            project_title: Optional project title
        
        Returns:
            Dict with team info
        """
        logger.info(f"[create_team] section_id={section_id}, name={name}, members={len(member_ids)}")
        
        try:
            # Validate section
            section = db.query(CourseSection).filter(CourseSection.id == section_id).first()
            if not section:
                return {"success": False, "error": "Section not found"}
            
            # Validate students
            students = db.query(Student).filter(Student.id.in_(member_ids)).all()
            if len(students) != len(member_ids):
                return {"success": False, "error": "Some students not found"}
            
            # Create team
            team = Team(
                name=name,
                section_id=section_id,
                project_title=project_title,
                status=TeamStatus.FORMING,
                min_members=max(1, len(member_ids) - 1),
                max_members=len(member_ids) + 2
            )
            db.add(team)
            db.flush()
            
            # Add members
            for student in students:
                member = TeamMember(
                    team_id=team.id,
                    student_id=student.id,
                    role=TeamRole.MEMBER
                )
                db.add(member)
            
            # Set first member as leader
            if students:
                first_member = db.query(TeamMember).filter(
                    TeamMember.team_id == team.id
                ).first()
                if first_member:
                    first_member.role = TeamRole.LEADER
            
            db.commit()
            
            return {
                "success": True,
                "team_id": team.id,
                "team_name": team.name,
                "member_count": len(students),
                "message": f"✅ Đã tạo nhóm '{name}' với {len(students)} thành viên"
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"[create_team] Error: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def update_contribution(
        db: Session,
        member_id: int,
        contribution_data: Dict
    ) -> Dict:
        """
        Update member's contribution metrics
        
        Args:
            db: Database session
            member_id: TeamMember ID
            contribution_data: Dict with metrics (score, commits, tasks, etc.)
        
        Returns:
            Updated member info
        """
        logger.info(f"[update_contribution] member_id={member_id}")
        
        try:
            member = db.query(TeamMember).filter(TeamMember.id == member_id).first()
            if not member:
                return {"success": False, "error": "Team member not found"}
            
            # Update metrics
            if "contribution_score" in contribution_data:
                member.contribution_score = contribution_data["contribution_score"]
                
                # Auto-assign contribution level
                score = contribution_data["contribution_score"]
                if score >= 90:
                    member.contribution_level = ContributionLevel.EXCELLENT
                elif score >= 70:
                    member.contribution_level = ContributionLevel.GOOD
                elif score >= 50:
                    member.contribution_level = ContributionLevel.AVERAGE
                else:
                    member.contribution_level = ContributionLevel.POOR
            
            if "commits_count" in contribution_data:
                member.commits_count = contribution_data["commits_count"]
            
            if "tasks_completed" in contribution_data:
                member.tasks_completed = contribution_data["tasks_completed"]
            
            if "tasks_assigned" in contribution_data:
                member.tasks_assigned = contribution_data["tasks_assigned"]
            
            if "meetings_attended" in contribution_data:
                member.meetings_attended = contribution_data["meetings_attended"]
            
            if "meetings_total" in contribution_data:
                member.meetings_total = contribution_data["meetings_total"]
            
            if "peer_ratings" in contribution_data:
                member.peer_ratings = json.dumps(contribution_data["peer_ratings"])
            
            db.commit()
            
            return {
                "success": True,
                "member_id": member.id,
                "contribution_score": member.contribution_score,
                "contribution_level": member.contribution_level.value if member.contribution_level else None,
                "completion_rate": member.completion_rate,
                "attendance_rate": member.attendance_rate,
                "message": "✅ Đã cập nhật đóng góp"
            }
            
        except Exception as e:
            db.rollback()
            logger.error(f"[update_contribution] Error: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def get_team_report(db: Session, team_id: int) -> Dict:
        """
        Generate comprehensive team report
        
        Args:
            db: Database session
            team_id: Team ID
        
        Returns:
            Detailed team report
        """
        logger.info(f"[get_team_report] team_id={team_id}")
        
        try:
            team = db.query(Team).filter(Team.id == team_id).first()
            if not team:
                return {"success": False, "error": "Team not found"}
            
            # Get active members
            members = db.query(TeamMember).filter(
                TeamMember.team_id == team_id,
                TeamMember.left_at.is_(None)
            ).all()
            
            # Calculate team metrics
            total_commits = sum(m.commits_count for m in members)
            total_tasks_completed = sum(m.tasks_completed for m in members)
            total_tasks_assigned = sum(m.tasks_assigned for m in members)
            
            avg_contribution = sum(m.contribution_score or 0 for m in members) / len(members) if members else 0
            avg_attendance = sum(m.attendance_rate for m in members) / len(members) if members else 0
            
            # Get recent activities
            activities = db.query(TeamActivity).filter(
                TeamActivity.team_id == team_id
            ).order_by(TeamActivity.created_at.desc()).limit(5).all()
            
            return {
                "success": True,
                "team": {
                    "id": team.id,
                    "name": team.name,
                    "status": team.status.value,
                    "project_title": team.project_title,
                    "member_count": len(members),
                    "github_repo": team.github_repo
                },
                "metrics": {
                    "total_commits": total_commits,
                    "total_tasks_completed": total_tasks_completed,
                    "total_tasks_assigned": total_tasks_assigned,
                    "completion_rate": (total_tasks_completed / total_tasks_assigned * 100) if total_tasks_assigned > 0 else 0,
                    "avg_contribution_score": round(avg_contribution, 2),
                    "avg_attendance_rate": round(avg_attendance, 2)
                },
                "members": [
                    {
                        "id": m.id,
                        "student_id": m.student_id,
                        "student_name": m.student.user.full_name if m.student and m.student.user else "Unknown",
                        "role": m.role.value,
                        "contribution_score": m.contribution_score,
                        "contribution_level": m.contribution_level.value if m.contribution_level else None,
                        "tasks_completion_rate": m.completion_rate,
                        "attendance_rate": m.attendance_rate,
                        "commits_count": m.commits_count
                    }
                    for m in members
                ],
                "recent_activities": [
                    {
                        "type": a.activity_type,
                        "title": a.title,
                        "completed_at": a.completed_at.isoformat() if a.completed_at else None,
                        "score": a.score
                    }
                    for a in activities
                ]
            }
            
        except Exception as e:
            logger.error(f"[get_team_report] Error: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
