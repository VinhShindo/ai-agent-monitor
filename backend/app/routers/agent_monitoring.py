"""
Agent System Monitoring API
Provides real-time metrics and health checks for AI Agent system
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Dict, List
from datetime import datetime

from app.database import get_db
from app.services.google_api_monitor import google_api_monitor, GoogleAPIService
from app.services.semantic_router import get_semantic_router
from app.services.agent_tools import tool_registry
from app.agents.orchestrator import AgentType

router = APIRouter(prefix="/api/agent/monitor", tags=["Agent Monitoring"])


@router.get("/health")
async def health_check() -> Dict:
    """
    Overall health check for agent system
    Returns status of all components
    """
    health = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {}
    }
    
    # Check tool registry
    try:
        tools = tool_registry.list_all()
        health["components"]["tool_registry"] = {
            "status": "healthy",
            "tools_count": len(tools),
            "categories": len(set(t.category for t in tools))
        }
    except Exception as e:
        health["components"]["tool_registry"] = {
            "status": "unhealthy",
            "error": str(e)
        }
        health["status"] = "degraded"
    
    # Check semantic router
    try:
        router_instance = get_semantic_router(AgentType)
        health["components"]["semantic_router"] = {
            "status": "healthy" if router_instance else "not_initialized",
            "initialized": router_instance is not None
        }
    except Exception as e:
        health["components"]["semantic_router"] = {
            "status": "error",
            "error": str(e)
        }
    
    # Check Google API monitor
    try:
        reports = google_api_monitor.get_all_usage_reports()
        health["components"]["google_api_monitor"] = {
            "status": "healthy",
            "services_tracked": len(reports)
        }
    except Exception as e:
        health["components"]["google_api_monitor"] = {
            "status": "error",
            "error": str(e)
        }
        health["status"] = "degraded"
    
    return health


@router.get("/google-api/usage")
async def get_google_api_usage() -> Dict:
    """
    Get detailed Google API usage statistics
    Includes per-service quota consumption
    """
    reports = google_api_monitor.get_all_usage_reports()
    
    # Calculate overall statistics
    total_requests = sum(r["total_requests"] for r in reports)
    total_errors = sum(r["total_errors"] for r in reports)
    
    # Find services approaching limits
    warnings = []
    for report in reports:
        minute_usage = report["usage"]["per_minute"]["percentage"]
        daily_usage = report["usage"]["per_day"]["percentage"]
        
        if minute_usage >= 0.8:
            warnings.append({
                "service": report["service"],
                "type": "per_minute",
                "usage": minute_usage,
                "message": f"{report['service']} at {minute_usage:.0%} of minute quota"
            })
        
        if daily_usage >= 0.8:
            warnings.append({
                "service": report["service"],
                "type": "per_day",
                "usage": daily_usage,
                "message": f"{report['service']} at {daily_usage:.0%} of daily quota"
            })
    
    return {
        "summary": {
            "total_requests": total_requests,
            "total_errors": total_errors,
            "error_rate": total_errors / max(total_requests, 1),
            "services": len(reports)
        },
        "warnings": warnings,
        "services": reports
    }


@router.get("/google-api/usage/{service}")
async def get_service_usage(service: str) -> Dict:
    """
    Get usage statistics for a specific Google API service
    
    Args:
        service: One of: sheets, docs, calendar, gmail, drive
    """
    try:
        service_enum = GoogleAPIService(service.lower())
        report = google_api_monitor.get_usage_report(service_enum)
        return report
    except ValueError:
        return {
            "error": f"Invalid service '{service}'. Valid: sheets, docs, calendar, gmail, drive"
        }


@router.post("/google-api/reset/{service}")
async def reset_service_quota(service: str) -> Dict:
    """
    Manually reset daily quota counter for a service
    Use with caution - only after confirmed quota refresh
    
    Args:
        service: One of: sheets, docs, calendar, gmail, drive
    """
    try:
        service_enum = GoogleAPIService(service.lower())
        google_api_monitor.reset_daily_counter(service_enum)
        return {
            "success": True,
            "message": f"Reset daily counter for {service}",
            "timestamp": datetime.now().isoformat()
        }
    except ValueError:
        return {
            "error": f"Invalid service '{service}'"
        }


@router.get("/tools")
async def list_tools() -> Dict:
    """
    List all registered tools with categories
    """
    tools = tool_registry.list_all()
    
    # Group by category
    by_category = {}
    for tool in tools:
        category = tool.category.value
        if category not in by_category:
            by_category[category] = []
        
        by_category[category].append({
            "name": tool.name,
            "description": tool.description[:100] + "..." if len(tool.description) > 100 else tool.description,
            "parameters_count": len(tool.parameters),
            "required_params": [p.name for p in tool.parameters if p.required]
        })
    
    return {
        "total_tools": len(tools),
        "categories": list(by_category.keys()),
        "tools_by_category": by_category
    }


@router.get("/tools/{tool_name}")
async def get_tool_details(tool_name: str) -> Dict:
    """
    Get detailed information about a specific tool
    """
    tool = tool_registry.get(tool_name)
    
    if not tool:
        return {
            "error": f"Tool '{tool_name}' not found",
            "available_tools": [t.name for t in tool_registry.list_all()]
        }
    
    return {
        "name": tool.name,
        "description": tool.description,
        "category": tool.category.value,
        "parameters": [
            {
                "name": p.name,
                "type": p.type,
                "description": p.description,
                "required": p.required,
                "enum": p.enum,
                "default": p.default
            }
            for p in tool.parameters
        ],
        "returns": tool.returns,
        "examples": tool.examples
    }


@router.get("/routing/test")
async def test_routing(query: str) -> Dict:
    """
    Test agent routing for a given query
    Shows which agent would be selected and confidence scores
    
    Args:
        query: User query to test routing for
    """
    try:
        # Get semantic router
        semantic_router = get_semantic_router(AgentType)
        
        # Get available agents
        available_agents = list(AgentType)
        
        # Get top 3 matches
        if semantic_router:
            top_matches = semantic_router.get_top_k_matches(query, available_agents, k=3)
            
            return {
                "query": query,
                "routing_method": "semantic",
                "top_matches": [
                    {
                        "agent": agent.value,
                        "confidence": float(score),
                        "selected": i == 0
                    }
                    for i, (agent, score) in enumerate(top_matches)
                ]
            }
        else:
            return {
                "query": query,
                "routing_method": "fallback",
                "message": "Semantic router not initialized"
            }
    
    except Exception as e:
        return {
            "error": str(e),
            "query": query
        }


@router.get("/stats")
async def get_system_stats() -> Dict:
    """
    Get overall system statistics
    """
    tools = tool_registry.list_all()
    google_reports = google_api_monitor.get_all_usage_reports()
    
    return {
        "timestamp": datetime.now().isoformat(),
        "tools": {
            "total": len(tools),
            "by_category": {
                cat: len([t for t in tools if t.category.value == cat])
                for cat in set(t.category.value for t in tools)
            }
        },
        "google_api": {
            "total_requests": sum(r["total_requests"] for r in google_reports),
            "total_errors": sum(r["total_errors"] for r in google_reports),
            "services": {
                r["service"]: {
                    "requests": r["total_requests"],
                    "errors": r["total_errors"],
                    "daily_usage_pct": r["usage"]["per_day"]["percentage"]
                }
                for r in google_reports
            }
        },
        "agents": {
            "available": [agent.value for agent in AgentType]
        }
    }


@router.get("/version")
async def get_version() -> Dict:
    """
    Get agent system version and feature flags
    """
    return {
        "version": "2.0",
        "phase": "Phase 2 - Quality Improvements",
        "features": {
            "react_agent": {
                "enabled": True,
                "max_iterations": 6,
                "max_retries": 3,
                "max_observation_length": 8000
            },
            "planning_agent": {
                "enabled": True,
                "integrated": True
            },
            "context_builder": {
                "enabled": True,
                "standardized": True
            },
            "parameter_validator": {
                "enabled": True,
                "strict_validation": True
            },
            "semantic_router": {
                "enabled": True,
                "three_tier": True
            },
            "google_api_monitor": {
                "enabled": True,
                "auto_rate_limiting": True
            }
        },
        "improvements": {
            "phase1": [
                "Enhanced error handling + retry (3x)",
                "Better observation handling (8KB)",
                "Planning Agent integration",
                "Task Runner retry"
            ],
            "phase2": [
                "Standardized context building",
                "Strict parameter validation",
                "Intelligent agent routing (3-tier)",
                "Google API monitoring & rate limiting"
            ]
        }
    }
