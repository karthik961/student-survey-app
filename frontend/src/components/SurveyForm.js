import React, { useState } from "react";
import API from "../services/api";

function SurveyForm() {
  const initialForm = {
    first_name: "",
    last_name: "",
    street_address: "",
    city: "",
    state: "",
    zip_code: "",
    telephone: "",
    email: "",
    survey_date: "",
    liked_most: "",
    interest_source: "",
    recommendation_likelihood: "",
    comments: ""
  };

  const [formData, setFormData] = useState(initialForm);

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    try {
      await API.post("/surveys", formData);
      alert("Survey submitted successfully");
      setFormData(initialForm);
    } catch (error) {
      console.error("Error submitting survey:", error);
      alert("Failed to submit survey");
    }
  };

  return (
    <div className="card">
      <h2 className="card-title">Student Survey Form</h2>
      <p className="card-subtitle">
        Fill out the form below and share your campus visit experience.
      </p>

      <form className="survey-form" onSubmit={handleSubmit}>
        <div className="form-group">
          <label>First Name</label>
          <input name="first_name" value={formData.first_name} onChange={handleChange} />
        </div>

        <div className="form-group">
          <label>Last Name</label>
          <input name="last_name" value={formData.last_name} onChange={handleChange} />
        </div>

        <div className="form-group form-group-full">
          <label>Street Address</label>
          <input name="street_address" value={formData.street_address} onChange={handleChange} />
        </div>

        <div className="form-group">
          <label>City</label>
          <input name="city" value={formData.city} onChange={handleChange} />
        </div>

        <div className="form-group">
          <label>State</label>
          <input name="state" value={formData.state} onChange={handleChange} />
        </div>

        <div className="form-group">
          <label>Zip Code</label>
          <input name="zip_code" value={formData.zip_code} onChange={handleChange} />
        </div>

        <div className="form-group">
          <label>Telephone</label>
          <input name="telephone" value={formData.telephone} onChange={handleChange} />
        </div>

        <div className="form-group">
          <label>Email</label>
          <input type="email" name="email" value={formData.email} onChange={handleChange} />
        </div>

        <div className="form-group">
          <label>Survey Date</label>
          <input type="date" name="survey_date" value={formData.survey_date} onChange={handleChange} />
        </div>

        <div className="form-group">
          <label>Liked Most</label>
          <select name="liked_most" value={formData.liked_most} onChange={handleChange}>
              <option value="">Select</option>
              <option value="Students">Students</option>
              <option value="Location">Location</option>
              <option value="Campus">Campus</option>
              <option value="Atmosphere">Atmosphere</option>
              <option value="Dorm Rooms">Dorm Rooms</option>
              <option value="Sports">Sports</option>
            </select>
        </div>

        <div className="form-group">
          <label>Interest Source</label>
          <select name="interest_source" value={formData.interest_source} onChange={handleChange}>
            <option value="">Select</option>
            <option value="Friends">Friends</option>
            <option value="Television">Television</option>
            <option value="Internet">Internet</option>
            <option value="Other">Other</option>
          </select>
        </div>

        <div className="form-group">
          <label>Recommendation Likelihood</label>
          <select
            name="recommendation_likelihood"
            value={formData.recommendation_likelihood}
            onChange={handleChange}
          >
            <option value="">Select</option>
            <option value="Very Likely">Very Likely</option>
            <option value="Likely">Likely</option>
            <option value="Neutral">Neutral</option>
            <option value="Unlikely">Unlikely</option>
            <option value="Very Unlikely">Very Unlikely</option>
          </select>
        </div>

        <div className="form-group form-group-full">
          <label>Comments</label>
          <textarea name="comments" value={formData.comments} onChange={handleChange} />
        </div>

        <div className="button-row">
          <button type="submit" className="btn btn-primary">Submit Survey</button>
          <button type="button" className="btn btn-secondary" onClick={() => setFormData(initialForm)}>
            Clear Form
          </button>
        </div>
      </form>
    </div>
  );
}

export default SurveyForm;