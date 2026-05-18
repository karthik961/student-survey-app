import React, { useEffect, useState } from "react";
import API from "../services/api";
import { Link } from "react-router-dom";

function SurveyList() {
  const [surveys, setSurveys] = useState([]);

  const fetchSurveys = async () => {
    try {
      const response = await API.get("/surveys");
      setSurveys(response.data);
    } catch (error) {
      console.error("Error fetching surveys:", error);
    }
  };

  const handleDelete = async (id) => {
    const confirmDelete = window.confirm("Are you sure you want to delete this survey?");
    if (!confirmDelete) return;

    try {
      await API.delete(`/surveys/${id}`);
      fetchSurveys();
    } catch (error) {
      console.error("Error deleting survey:", error);
      alert("Failed to delete survey");
    }
  };

  useEffect(() => {
    fetchSurveys();
  }, []);

  return (
    <div className="card">
      <h2 className="card-title">All Surveys</h2>
      <p className="card-subtitle">View, edit, and delete submitted survey records.</p>

      {surveys.length === 0 ? (
        <p className="empty-state">No surveys found.</p>
      ) : (
        <div className="table-wrapper">
          <table className="survey-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>First Name</th>
                <th>Last Name</th>
                <th>Email</th>
                <th>City</th>
                <th>State</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {surveys.map((survey) => (
                <tr key={survey.id}>
                  <td>{survey.id}</td>
                  <td>{survey.first_name}</td>
                  <td>{survey.last_name}</td>
                  <td>{survey.email}</td>
                  <td>{survey.city}</td>
                  <td>{survey.state}</td>
                  <td>
                    <div className="action-buttons">
                      <Link to={`/edit/${survey.id}`}>
                        <button className="btn btn-warning">Edit</button>
                      </Link>
                      <button className="btn btn-danger" onClick={() => handleDelete(survey.id)}>
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default SurveyList;