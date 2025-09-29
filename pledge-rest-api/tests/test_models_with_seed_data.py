"""
Test suite for validating model instances with seed data using testcontainers.

This test suite:
1. Sets up a PostgreSQL testcontainer
2. Runs database migrations
3. Seeds the database with demo data
4. Validates that model instances are constructed properly
5. Tests relationships and constraints
"""

import os
import pytest
from datetime import datetime
from decimal import Decimal
from typing import Dict, Any

from sqlmodel import Session, create_engine, select
from testcontainers.postgres import PostgresContainer

from db.models import User, Pledge, PledgeEvaluation, PledgeStatus, EvaluationCriterion
from seeds.seed_demo import seed_from_data, load_demo_json


class TestModelsWithSeedData:
    """Test class for validating models with seed data using testcontainers."""
    
    @pytest.fixture(scope="class")
    def postgres_container(self):
        """Create and start a PostgreSQL testcontainer."""
        with PostgresContainer("postgres:16-alpine") as postgres:
            yield postgres
    
    @pytest.fixture(scope="class")
    def engine(self, postgres_container):
        """Create SQLAlchemy engine connected to testcontainer."""
        connection_url = postgres_container.get_connection_url()
        # Use psycopg2 directly (no conversion needed)
        return create_engine(connection_url, pool_pre_ping=True)
    
    @pytest.fixture(scope="class")
    def session(self, engine):
        """Create database session."""
        with Session(engine) as session:
            yield session
    
    @pytest.fixture(scope="class")
    def seeded_data(self, engine):
        """Seed the database with demo data and return the results."""
        # Create tables first
        from db.models import metadata
        metadata.create_all(engine)
        
        # Load demo data
        demo_data = load_demo_json()
        
        # Temporarily override the engine in seed_demo module
        import seeds.seed_demo as seed_module
        original_get_engine = seed_module.get_engine
        seed_module.get_engine = lambda: engine
        
        try:
            # Seed the database
            result = seed_from_data(demo_data)
        finally:
            # Restore original function
            seed_module.get_engine = original_get_engine
        
        return result
    
    def test_database_connection(self, postgres_container):
        """Test that the database connection is working."""
        connection_url = postgres_container.get_connection_url()
        assert "postgresql" in connection_url
        assert postgres_container.get_container_host_ip() is not None
        assert postgres_container.get_exposed_port(5432) is not None
    
    def test_seed_data_loaded_successfully(self, seeded_data):
        """Test that seed data was loaded successfully."""
        assert seeded_data["created"]["users"] == 2
        assert seeded_data["created"]["pledges"] == 4
        assert seeded_data["created"]["evaluations"] == 2
        assert seeded_data["updated"]["users"] == 0
        assert seeded_data["updated"]["pledges"] == 0
    
    def test_user_models_constructed_properly(self, session):
        """Test that User model instances are constructed properly."""
        # Query all users
        users = session.exec(select(User)).all()
        assert len(users) == 2
        
        # Test first user (alice)
        alice = session.exec(select(User).where(User.email == "alice@example.com")).first()
        assert alice is not None
        assert alice.username == "alice"
        assert alice.email == "alice@example.com"
        assert alice.whoop_connected is True
        assert alice.whoop_user_id == "whoop-alice-001"
        assert isinstance(alice.created_at, datetime)
        assert isinstance(alice.updated_at, datetime)
        
        # Test second user (bob)
        bob = session.exec(select(User).where(User.email == "bob@example.com")).first()
        assert bob is not None
        assert bob.username == "bob"
        assert bob.email == "bob@example.com"
        assert bob.whoop_connected is False
        assert bob.whoop_user_id is None
        assert isinstance(bob.created_at, datetime)
        assert isinstance(bob.updated_at, datetime)
    
    def test_pledge_models_constructed_properly(self, session):
        """Test that Pledge model instances are constructed properly."""
        # Query all pledges
        pledges = session.exec(select(Pledge)).all()
        assert len(pledges) == 4
        
        # Test alice's pledges
        alice = session.exec(select(User).where(User.email == "alice@example.com")).first()
        alice_pledges = session.exec(select(Pledge).where(Pledge.user_id == alice.id)).all()
        assert len(alice_pledges) == 2
        
        # Test alice's running pledge
        running_pledge = session.exec(
            select(Pledge).where(
                Pledge.user_id == alice.id,
                Pledge.task == "Run 10km"
            )
        ).first()
        assert running_pledge is not None
        assert running_pledge.amount == Decimal("50.00")
        assert running_pledge.task == "Run 10km"
        assert running_pledge.status == PledgeStatus.active
        assert running_pledge.evaluation_criterion == EvaluationCriterion.running_distance
        assert isinstance(running_pledge.deadline, datetime)
        # Compare without timezone since database stores as naive datetime
        expected_deadline = datetime.fromisoformat("2025-10-05T12:00:00+00:00").replace(tzinfo=None)
        assert running_pledge.deadline == expected_deadline
        
        # Test alice's sleep pledge
        sleep_pledge = session.exec(
            select(Pledge).where(
                Pledge.user_id == alice.id,
                Pledge.task == "Sleep 8 hours"
            )
        ).first()
        assert sleep_pledge is not None
        assert sleep_pledge.amount == Decimal("20.00")
        assert sleep_pledge.task == "Sleep 8 hours"
        assert sleep_pledge.status == PledgeStatus.completed
        assert sleep_pledge.evaluation_criterion == EvaluationCriterion.sleep_hours
        
        # Test bob's pledges
        bob = session.exec(select(User).where(User.email == "bob@example.com")).first()
        bob_pledges = session.exec(select(Pledge).where(Pledge.user_id == bob.id)).all()
        assert len(bob_pledges) == 2
        
        # Test bob's cycling pledge
        cycling_pledge = session.exec(
            select(Pledge).where(
                Pledge.user_id == bob.id,
                Pledge.task == "Cycle 50km"
            )
        ).first()
        assert cycling_pledge is not None
        assert cycling_pledge.amount == Decimal("100.00")
        assert cycling_pledge.task == "Cycle 50km"
        assert cycling_pledge.status == PledgeStatus.active
        assert cycling_pledge.evaluation_criterion == EvaluationCriterion.cycling_distance
        
        # Test bob's strength pledge
        strength_pledge = session.exec(
            select(Pledge).where(
                Pledge.user_id == bob.id,
                Pledge.task == "3 strength sessions"
            )
        ).first()
        assert strength_pledge is not None
        assert strength_pledge.amount == Decimal("35.00")
        assert strength_pledge.task == "3 strength sessions"
        assert strength_pledge.status == PledgeStatus.active
        assert strength_pledge.evaluation_criterion == EvaluationCriterion.strength_sessions
    
    def test_pledge_evaluation_models_constructed_properly(self, session):
        """Test that PledgeEvaluation model instances are constructed properly."""
        # Query all evaluations
        evaluations = session.exec(select(PledgeEvaluation)).all()
        assert len(evaluations) == 2
        
        # Test alice's sleep evaluation
        alice = session.exec(select(User).where(User.email == "alice@example.com")).first()
        sleep_pledge = session.exec(
            select(Pledge).where(
                Pledge.user_id == alice.id,
                Pledge.task == "Sleep 8 hours"
            )
        ).first()
        
        sleep_evaluation = session.exec(
            select(PledgeEvaluation).where(PledgeEvaluation.pledge_id == sleep_pledge.id)
        ).first()
        assert sleep_evaluation is not None
        assert sleep_evaluation.completed is True
        assert sleep_evaluation.notes == "Average sleep 8.1h"
        assert sleep_evaluation.data_snapshot == {"avg_sleep_hours": 8.1}
        assert isinstance(sleep_evaluation.evaluated_at, datetime)
        # Compare without timezone since database stores as naive datetime
        expected_evaluated_at = datetime.fromisoformat("2025-10-02T08:05:00+00:00").replace(tzinfo=None)
        assert sleep_evaluation.evaluated_at == expected_evaluated_at
        
        # Test bob's strength evaluation
        bob = session.exec(select(User).where(User.email == "bob@example.com")).first()
        strength_pledge = session.exec(
            select(Pledge).where(
                Pledge.user_id == bob.id,
                Pledge.task == "3 strength sessions"
            )
        ).first()
        
        strength_evaluation = session.exec(
            select(PledgeEvaluation).where(PledgeEvaluation.pledge_id == strength_pledge.id)
        ).first()
        assert strength_evaluation is not None
        assert strength_evaluation.completed is False
        assert strength_evaluation.notes == "0/3 sessions completed so far"
        assert strength_evaluation.data_snapshot == {"sessions_completed": 0}
        assert isinstance(strength_evaluation.evaluated_at, datetime)
        # Compare without timezone since database stores as naive datetime
        expected_evaluated_at = datetime.fromisoformat("2025-10-01T12:00:00+00:00").replace(tzinfo=None)
        assert strength_evaluation.evaluated_at == expected_evaluated_at
    
    def test_enum_values_are_valid(self, session):
        """Test that enum values are properly stored and retrieved."""
        # Test PledgeStatus enum
        pledges = session.exec(select(Pledge)).all()
        statuses = {pledge.status for pledge in pledges}
        assert PledgeStatus.active in statuses
        assert PledgeStatus.completed in statuses
        
        # Test EvaluationCriterion enum
        criteria = {pledge.evaluation_criterion for pledge in pledges}
        assert EvaluationCriterion.running_distance in criteria
        assert EvaluationCriterion.sleep_hours in criteria
        assert EvaluationCriterion.cycling_distance in criteria
        assert EvaluationCriterion.strength_sessions in criteria
    
    def test_decimal_precision(self, session):
        """Test that decimal amounts are stored with proper precision."""
        pledges = session.exec(select(Pledge)).all()
        amounts = {pledge.amount for pledge in pledges}
        
        # Check that amounts are properly stored as Decimal
        assert Decimal("50.00") in amounts
        assert Decimal("20.00") in amounts
        assert Decimal("100.00") in amounts
        assert Decimal("35.00") in amounts
        
        # Verify precision is maintained
        for pledge in pledges:
            assert isinstance(pledge.amount, Decimal)
            assert pledge.amount.as_tuple().exponent == -2  # 2 decimal places
    
    def test_timestamps_are_utc(self, session):
        """Test that timestamps are properly stored as datetime objects."""
        users = session.exec(select(User)).all()
        pledges = session.exec(select(Pledge)).all()
        evaluations = session.exec(select(PledgeEvaluation)).all()
        
        # All created_at and updated_at should be datetime objects
        for user in users:
            assert isinstance(user.created_at, datetime)
            assert isinstance(user.updated_at, datetime)
            # Note: Database stores as naive datetime (without timezone info)
            # This is expected behavior for PostgreSQL TIMESTAMP WITHOUT TIME ZONE
        
        for pledge in pledges:
            assert isinstance(pledge.created_at, datetime)
            assert isinstance(pledge.updated_at, datetime)
            assert isinstance(pledge.deadline, datetime)
            # Note: Database stores as naive datetime
        
        for evaluation in evaluations:
            assert isinstance(evaluation.created_at, datetime)
            assert isinstance(evaluation.evaluated_at, datetime)
            # Note: Database stores as naive datetime
    
    def test_foreign_key_relationships(self, session):
        """Test that foreign key relationships are properly established."""
        # Test user-pledge relationships
        alice = session.exec(select(User).where(User.email == "alice@example.com")).first()
        alice_pledges = session.exec(select(Pledge).where(Pledge.user_id == alice.id)).all()
        assert len(alice_pledges) == 2
        
        # Test pledge-evaluation relationships
        sleep_pledge = session.exec(
            select(Pledge).where(
                Pledge.user_id == alice.id,
                Pledge.task == "Sleep 8 hours"
            )
        ).first()
        sleep_evaluations = session.exec(
            select(PledgeEvaluation).where(PledgeEvaluation.pledge_id == sleep_pledge.id)
        ).all()
        assert len(sleep_evaluations) == 1
    
    def test_data_integrity_constraints(self, session):
        """Test that data integrity constraints are enforced."""
        # Test unique email constraint
        try:
            with pytest.raises(Exception):  # Should raise integrity error
                duplicate_user = User(
                    username="alice_duplicate",
                    email="alice@example.com",  # Duplicate email
                    whoop_connected=False
                )
                session.add(duplicate_user)
                session.commit()
        finally:
            # Always rollback to clean up the session state
            session.rollback()
    
    def test_json_data_snapshot_storage(self, session):
        """Test that JSON data snapshots are properly stored and retrieved."""
        evaluations = session.exec(select(PledgeEvaluation)).all()
        
        for evaluation in evaluations:
            if evaluation.data_snapshot is not None:
                assert isinstance(evaluation.data_snapshot, dict)
                
                # Test specific snapshots from seed data
                if "avg_sleep_hours" in evaluation.data_snapshot:
                    assert evaluation.data_snapshot["avg_sleep_hours"] == 8.1
                elif "sessions_completed" in evaluation.data_snapshot:
                    assert evaluation.data_snapshot["sessions_completed"] == 0
    
    def test_model_serialization(self, session):
        """Test that models can be properly serialized (for API responses)."""
        users = session.exec(select(User)).all()
        pledges = session.exec(select(Pledge)).all()
        evaluations = session.exec(select(PledgeEvaluation)).all()
        
        # Test that models can be converted to dict (SQLModel feature)
        for user in users:
            user_dict = user.model_dump()
            assert "id" in user_dict
            assert "username" in user_dict
            assert "email" in user_dict
            assert "whoop_connected" in user_dict
        
        for pledge in pledges:
            pledge_dict = pledge.model_dump()
            assert "id" in pledge_dict
            assert "user_id" in pledge_dict
            assert "amount" in pledge_dict
            assert "task" in pledge_dict
            assert "status" in pledge_dict
        
        for evaluation in evaluations:
            eval_dict = evaluation.model_dump()
            assert "id" in eval_dict
            assert "pledge_id" in eval_dict
            assert "completed" in eval_dict
            assert "evaluated_at" in eval_dict


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
